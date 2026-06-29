from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
import os
from dotenv import load_dotenv
from email_service import fatura_maillerini_getir
from pydantic import BaseModel, Field
from typing import List
from langchain_core.messages import SystemMessage

load_dotenv()

# 1. HAFIZA (State)
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]

# --- VERİ AYRIŞTIRMA (PARSING) ŞEMALARI ---
# Veri şemanı şu şekilde güncelleyerek LLM'i hataya zorla
class Abonelik(BaseModel):
    uygulama_adi: str = Field(..., description="Uygulama adı")
    fiyat: float = Field(..., description="Kesin fiyat, bulamazsan 0.0 yaz")
    para_birimi: str = Field(..., description="TL, USD, EUR vb.")


class AbonelikListesi(BaseModel):
    abonelikler: List[Abonelik] = Field(description="Bulunan düzenli dijital aboneliklerin listesi")

llm = ChatOpenAI(model="gpt-4o" , api_key=os.getenv("OPENAI_API_KEY"))
# Agent içindeki structured_output kullanımı
# Bu komut, GPT'nin JSON dışına çıkmasını engeller.
yapilandirilmis_llm = llm.with_structured_output(AbonelikListesi)

# 2. BEYİN DÜĞÜMÜ (Node) - GÜNCELLENDİ
def ajan_dusunsun(state: AgentState):
    print("🧠 [Ajan Düşünüyor...]")
    
    # Ajanımıza kimliğini ve sistemdeki yeteneklerini öğretiyoruz
    sistem_mesaji = SystemMessage(content="""Sen profesyonel bir Dijital Bütçe ve Abonelik Asistanısın. 
    Kullanıcının e-postalarını okuma, faturalarını analiz etme ve aboneliklerini bulma yeteneğine SAHİPSİN (bu işlemler senin kararlarınla arka plandaki servisler tarafından yapılır).
    
    KURALLAR:
    1. Asla 'e-postalara veya kişisel verilere erişimim yok' deme. Sen bu sistemin bir parçasısın.
    2. Kullanıcı e-postalarını kontrol etmeni veya aboneliklerini bulmanı istediğinde, ona sadece işlemi başlattığını söyle (Örn: 'Hemen e-postalarınızı tarıyorum, lütfen bekleyin...'). Uzun uzun nasıl yapacağını anlatma.
    """)
    
    # Mevcut mesajların en başına sistem mesajını ekleyerek modelin bağlamı anlamasını sağlıyoruz
    mesajlar = [sistem_mesaji] + state["messages"]
    response = llm.invoke(mesajlar)
    
    return {"messages": [response]}
from database import SessionLocal, UsageLog

def analiz_et_ve_oner(subscription_id: int):
    """Veritabanındaki kullanım süresine bakarak iptal önerisi yapar."""
    db = SessionLocal()
    try:
        # İlgili aboneliğin son kullanım verisini çek
        logs = db.query(UsageLog).filter(UsageLog.subscription_id == subscription_id).all()
        
        if not logs: 
            return "Henüz kullanım verisi yok."
        
        son_kullanim = logs[-1].usage_minutes_weekly
        
        # Karar Motoru: Eğer haftalık 30 dakikadan az kullanılıyorsa uyar
        if son_kullanim < 30:
            return f"⚠️ UYARI: Bu uygulamayı haftada sadece {son_kullanim} dakika kullanıyorsun. Boşa para ödüyor olabilirsin, iptal etmeyi düşün!"
        
        return f"✅ AKTİF: Haftada {son_kullanim} dakika kullanım ile düzenli faydalanıyorsun."
    finally:
        db.close()
# 3. AKSİYON DÜĞÜMÜ (Akıllı Veri Ayrıştırma Katmanı)
def aksiyon_al(state: AgentState):
    print("☁️ [Bulut Ajanı]: Gmail API üzerinden faturalar taranıyor...")
    
    kullanici_mesajlari = []
    for m in state["messages"]:
        if isinstance(m, dict) and m.get("role") == "user":
            kullanici_mesajlari.append(m)
        elif not isinstance(m, dict) and getattr(m, 'type', '') == 'human':
            kullanici_mesajlari.append(m)
            
    if not kullanici_mesajlari:
        return {"messages": [{"role": "assistant", "content": "Giriş bilgilerinizi bekliyorum."}]}

    try:
        abonelikler_raw = fatura_maillerini_getir()
        
        # Eğer liste dönmediyse (e-posta yoksa veya hata varsa) doğrudan ilet
        if not isinstance(abonelikler_raw, list) or not abonelikler_raw:
            return {"messages": [{"role": "assistant", "content": str(abonelikler_raw)}]}
            
        fatura_metni = "\n- ".join(abonelikler_raw)
        
        # Ajan için katı kurallar içeren Prompt (Halüsinasyon Engellendi)
        sistem_mesaji = f"""
        Aşağıdaki e-posta verilerini (Gönderen, Konu ve İçerik) incele ve SADECE düzenli dijital abonelikleri çıkar.
        
        KESİN KURALLAR (BUNLARA UYMAZSAN SİSTEM ÇÖKER):
        1. Fiyat metinde AÇIKÇA YAZMIYORSA, fiyatı asla tahmin etme/uydurma! Fiyatı bulamazsan 0.0 yaz.
        2. MediaMarkt, Hepsiburada, Trendyol, Yemeksepeti, Migros gibi fiziksel e-ticaret siparişlerini KESİNLİKLE YOK SAY.
        3. FACEIT gibi ücretsiz (0 TL) e-postaları veya şifre sıfırlama maillerini yoksay.
        4. TurkNet gibi ev interneti veya elektrik/su faturalarını YOKSAY.
        
        İşte e-posta verileri:
        {fatura_metni}
        """
        
        print("🧠 [Veri Katmanı]: GPT-4o ham veriyi JSON'a çeviriyor ve gürültüyü temizliyor...")
        
        # Büyünün gerçekleştiği yer: LLM'i belirli bir JSON şemasına zorluyoruz
        yapilandirilmis_llm = llm.with_structured_output(AbonelikListesi)
        sonuc = yapilandirilmis_llm.invoke(sistem_mesaji)
        
        # API veya Mobil UI için JSON verisini hazırladık, şimdi kullanıcıya göstermek için metne çeviriyoruz
        if not sonuc.abonelikler:
            yanit = "E-postalarını taradım ancak geçerli bir düzenli dijital abonelik bulamadım."
        else:
            yanit = "İşte e-postalarından başarıyla ayıkladığım aktif dijital aboneliklerin:\n\n"
            for abn in sonuc.abonelikler:
                yanit += f"* **{abn.uygulama_adi}**: {abn.fiyat} {abn.para_birimi}\n"
                
        return {"messages": [{"role": "assistant", "content": yanit}]}
        
    except Exception as e:
        print(f"HATA: {e}")
        return {"messages": [{"role": "assistant", "content": "E-postalarına erişirken veya verileri işlerken bir sorun oluştu."}]}
    
def karar_ver(state: AgentState):
    kullanici_mesajlari = []
    
    for m in state["messages"]:
        if isinstance(m, dict) and m.get("role") == "user":
            kullanici_mesajlari.append(m)
        elif not isinstance(m, dict) and getattr(m, 'type', '') == 'human':
            kullanici_mesajlari.append(m)
            
    if kullanici_mesajlari:
        son_mesaj = kullanici_mesajlari[-1]
        icerik = son_mesaj.content.lower() if hasattr(son_mesaj, 'content') else son_mesaj["content"].lower()
        
        # Trafik Polisi Karar Mantığı (Genişletildi)
        tetikleyici_kelimeler = ["evet", "@", "kontrol", "bul", "abonelik", "fatura", "tara"]
        
        if any(kelime in icerik for kelime in tetikleyici_kelimeler):
            print("🚦 [Trafik Polisi]: E-posta tarama isteği algılandı, 'aksiyon_al' düğümüne yönlendiriliyor.")
            return "aksiyona_git"
    
    print("🚦 [Trafik Polisi]: Onay yok veya işlem bitti, akış sonlandırılıyor.")
    return "bitir"

# ==========================================
# 5. HARİTAYI ÇİZİYORUZ (Graph Compilation)
# ==========================================
workflow = StateGraph(AgentState)

# Düğümleri (Nodes) ekliyoruz
workflow.add_node("ajan", ajan_dusunsun)
workflow.add_node("aksiyon_al", aksiyon_al)

# Başlangıç noktasını belirliyoruz
workflow.set_entry_point("ajan")

# Şartlı Yönlendirmeyi (Conditional Edge) ekliyoruz
workflow.add_conditional_edges(
    "ajan",
    karar_ver,
    {
        "aksiyona_git": "aksiyon_al", # Eğer polis 'aksiyona_git' derse aksiyon_al düğümüne git
        "bitir": END                  # Eğer polis 'bitir' derse sistemi durdur
    }
)

# Aksiyon bittikten sonra grafiği sonlandır
workflow.add_edge("aksiyon_al", END)

# Motoru derliyoruz
graph = workflow.compile()