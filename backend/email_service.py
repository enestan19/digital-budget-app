import os.path
import base64
from bs4 import BeautifulSoup
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def authenticate_gmail():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds)

def get_email_body(payload):
    """Gelişmiş e-posta gövdesi ayrıştırıcısı (MIME yapısını çözer)."""
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain':
                data = part['body'].get('data')
                if data:
                    return base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            elif part['mimeType'] == 'text/html':
                data = part['body'].get('data')
                if data:
                    html = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                    return BeautifulSoup(html, 'html.parser').get_text(separator=' ', strip=True)
    elif 'body' in payload and 'data' in payload['body']:
        data = payload['body']['data']
        html = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
        return BeautifulSoup(html, 'html.parser').get_text(separator=' ', strip=True)
    return ""

def fatura_maillerini_getir():
    """Tüm e-posta gövdesini (Full Body) temizleyerek okur."""
    service = authenticate_gmail()
    
    # Kapsamı iyice genişlettik. Apple, Google, Microsoft faturalarını yakalamak için.
    # Sadece konu başlığına değil, doğrudan bu şirketlerin e-posta adreslerinden gelenleri tara
    query = "from:(apple.com OR google.com OR netflix.com OR spotify.com OR youtube.com OR linkedin.com OR coursera.org) (fatura OR receipt OR subscription)"    
    try:
        # Arama limitini yükselttik, eski abonelikleri de bulabilmek için.
        results = service.users().messages().list(userId='me', q=query, maxResults=30).execute()
        messages = results.get('messages', [])

        abonelik_detaylari = []
        if not messages:
            return "Abonelik e-postası bulunamadı."

        for msg in messages:
            msg_detail = service.users().messages().get(
                userId='me', 
                id=msg['id'], 
                format='full'  # Artık sadece meta veri değil, FULL e-postayı çekiyoruz.
            ).execute()
            
            payload = msg_detail.get('payload', {})
            headers = payload.get('headers', [])
            
            gonderen = next((h['value'] for h in headers if h['name'] == 'From'), 'Bilinmiyor')
            konu = next((h['value'] for h in headers if h['name'] == 'Subject'), 'Konu Yok')
            
            # İçeriği al, HTML'den temizle ve token tasarrufu için ilk 1000 karakterini al (Fiyat genelde buradadır)
            ham_govde = get_email_body(payload)
            temiz_govde = ham_govde[:1000] 
            
            zengin_metin = f"GÖNDEREN: {gonderen}\nKONU: {konu}\nİÇERİK: {temiz_govde}\n{'-'*30}"
            abonelik_detaylari.append(zengin_metin)
            
        return abonelik_detaylari
        
    except Exception as e:
        print(f"Gmail API Hatası: {e}")
        return "E-postalar taranırken bir hata oluştu."