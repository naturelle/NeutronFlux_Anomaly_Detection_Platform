import requests
import time
import random
import json

# Canlı veri göndereceğimiz API adresi
API_URL = "http://127.0.0.1:5000/api/predict_anomaly"

# Veri gönderme sıklığı (saniye cinsinden)
INTERVAL_SECONDS = 5

# Simüle edilecek sensörler
SENSORS = ['KKS_001', 'KKS_002', 'KKS_003']

def generate_live_data(sensor_id):
    """Rastgele nötron akısı değeri ve bazen anomali üreten fonksiyon"""
    base_flux = random.uniform(180, 220)
    
    is_anomaly = random.random() < 0.05
    if is_anomaly:
        anomaly_type = random.choice(['drop', 'spike'])
        if anomaly_type == 'drop':
            flux_value = random.uniform(80, 150)
        else: # 'spike'
            flux_value = random.uniform(250, 320)
    else:
        flux_value = random.uniform(base_flux - 10, base_flux + 10)
    
    return {
        "sensor_id": sensor_id,
        "neutron_flux": flux_value  # <-- Anahtar adını bu şekilde güncelleyin.
    }

def send_data_to_api(data):
    """Hazırlanan veriyi Flask API'ye POST isteği olarak gönderir"""
    try:
        response = requests.post(API_URL, json=data)
        response.raise_for_status() # HTTP hatalarını kontrol et
        print(f"Veri başarıyla gönderildi: {json.dumps(response.json(), indent=2)}")
    except requests.exceptions.RequestException as e:
        print(f"Hata: API isteği gönderilemedi. Hata: {e}")

if __name__ == "__main__":
    print(f"Canlı veri beslemesi başlatıldı. Her {INTERVAL_SECONDS} saniyede bir veri gönderilecek.")
    print("Çıkmak için CTRL+C'ye basın.")
    try:
        while True:
            for sensor in SENSORS:
                data = generate_live_data(sensor)
                send_data_to_api(data)
                time.sleep(INTERVAL_SECONDS / len(SENSORS)) # Sensörler arasında bekle
            
            time.sleep(INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Veri beslemesi durduruldu.")