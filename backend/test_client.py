import asyncio
import websockets
import json

async def test_ajan():
    uri = "ws://127.0.0.1:8000/ws/ajan"
    try:
        async with websockets.connect(uri) as websocket:
            print("🔗 Sunucuya bağlanıldı!")
            
            # Ajana e-postaları kontrol etmesini söyleyen test mesajı
            mesaj = {
                "content": "E-postalarımı kontrol et ve aboneliklerimi bul.",
                "thread_id": "test_kullanicisi_1"
            }
            await websocket.send(json.dumps(mesaj))
            print("📤 Mesaj gönderildi, yanıt bekleniyor...\n")

            while True:
                yanit_data = await websocket.recv()
                yanit = json.loads(yanit_data)
                print(f"🤖 [Ajan - {yanit.get('step', 'unknown')}]: {yanit.get('message', '')}")
                
                # İşlem bitince döngüden çıkmak için
                if yanit.get('step') == '__end__':
                    print("\n✅ Test başarıyla tamamlandı.")
                    break
    except Exception as e:
        print(f"❌ Bağlantı hatası: {e}")

asyncio.run(test_ajan())