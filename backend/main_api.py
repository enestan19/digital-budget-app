from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware  # EKSİK IMPORT EKLENDİ
from agent_graph import graph
import json
from pydantic import BaseModel
from database import SessionLocal, UsageLog, Subscription

class UsageUpdate(BaseModel):
    app_name: str
    usage_minutes_weekly: int


api = FastAPI()

# Veriyi alıp veritabanına kaydeden API
@api.post("/update-usage")
async def update_usage(data: UsageUpdate):
    db = SessionLocal()
    try:
        # İlgili aboneliği ismine göre bul
        sub = db.query(Subscription).filter(Subscription.name == data.app_name).first()
        
        if sub:
            new_log = UsageLog(
                subscription_id=sub.id, 
                usage_minutes_weekly=data.usage_minutes_weekly
            )
            db.add(new_log)
            db.commit()
            return {"status": "success", "message": f"{data.app_name} kullanım verisi güncellendi."}
        else:
            return {"status": "error", "message": "Abonelik bulunamadı."}
    finally:
        db.close() # Ölçeklenebilirlik için veritabanı bağlantısını mutlaka kapatıyoruz


# 'app' yerine 'api' değişkenini kullanıyoruz
api.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _mesaj_icerigi(son_mesaj) -> str:
    """LangChain nesnesi veya sözlük fark etmeksizin mesaj içeriğini okur."""
    if hasattr(son_mesaj, "content"):
        return son_mesaj.content
    if isinstance(son_mesaj, dict):
        return son_mesaj.get("content", "")
    return str(son_mesaj)

@api.websocket("/ws/ajan")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    while True:
        mesaj_data = await websocket.receive_text()
        mesaj = json.loads(mesaj_data)
        kullanici_mesaji = mesaj.get("content")
        thread_id = mesaj.get("thread_id", "anonim")
        config = {"configurable": {"thread_id": thread_id}}

        # 'app.astream' yerine 'graph.astream' kullanıyoruz çünkü import edilen grafiğin adı 'graph'
        async for output in graph.astream(
            {"messages": [{"role": "user", "content": kullanici_mesaji}]},
            config=config,
        ):
            for key, value in output.items():
                mesaj_listesi = value.get("messages", [])
                if mesaj_listesi:
                    son_mesaj = mesaj_listesi[-1]
                    
                    if hasattr(son_mesaj, "content"):
                        mesaj_icerigi = son_mesaj.content
                    elif isinstance(son_mesaj, dict):
                        mesaj_icerigi = son_mesaj.get("content", str(son_mesaj))
                    else:
                        mesaj_icerigi = str(son_mesaj)
                else:
                    mesaj_icerigi = f"{key} aşaması devam ediyor..."

                await websocket.send_json({
                    "step": key,
                    "status": "in_progress",
                    "message": mesaj_icerigi,
                })
