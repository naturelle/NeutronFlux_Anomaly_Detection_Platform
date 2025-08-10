import pyodbc
import pandas as pd
import joblib
from app import get_db_connection, anomaly_model

def analyze_and_update_data():
    """
    Veritabanındaki anomali skoru boş olan tüm veriyi çeker,
    model ile analiz eder ve sonuçları veritabanına geri yazar.
    """
    if anomaly_model is None:
        print("Hata: Anomali tespiti modeli yüklü değil. Lütfen app.py dosyasını kontrol edin.")
        return

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            print("Hata: Veritabanı bağlantısı kurulamadı.")
            return

        print("Veritabanı bağlantısı başarılı.")
        cursor = conn.cursor()

        # Anomali skoru ve model tahmini boş olan verileri çek
        query = """
        SELECT DataID, SensorID, Timestamp, NeutronFlux
        FROM SensorData
        WHERE AnomalyScore IS NULL
        ORDER BY Timestamp ASC;
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        
        if not rows:
            print("Analiz edilecek yeni veri bulunamadı.")
            return

        print(f"Analiz edilecek {len(rows)} adet tarihsel veri bulundu.")

        # Pandas DataFrame oluştur
        # Burada sütun adını 'Neutron_Flux' olarak ayarlıyoruz
        df = pd.DataFrame([
            (row.DataID, row.SensorID, row.Timestamp, float(row.NeutronFlux)) for row in rows
        ], columns=['DataID', 'SensorID', 'Timestamp', 'Neutron_Flux'])
        
        # Sadece 'Neutron_Flux' sütununu kullanarak anomali tespiti yap
        df_for_model = df[['Neutron_Flux']]
        df['AnomalyScore'] = anomaly_model.decision_function(df_for_model)
        df['IsAnomaly'] = anomaly_model.predict(df_for_model)
        
        # Tahmin sonuçlarını veritabanı için hazırla
        df['IsAnomaly'] = df['IsAnomaly'].apply(lambda x: 1 if x == -1 else 0)
        df['PredictedByModel'] = 'IsolationForest_v1'
        
        # Veritabanına toplu güncelleme (bulk update) yapma
        update_query = """
        UPDATE SensorData
        SET IsAnomaly = ?, AnomalyScore = ?, PredictedByModel = ?
        WHERE DataID = ?;
        """
        
        # Güncellenecek veriyi tuple listesi olarak hazırla
        data_to_update = [
            (row.IsAnomaly, row.AnomalyScore, row.PredictedByModel, row.DataID)
            for _, row in df.iterrows()
        ]

        print("Tarihsel veriler güncelleniyor...")
        cursor.fast_executemany = True
        cursor.executemany(update_query, data_to_update)
        conn.commit()
        print(f"{len(df)} adet veri satırı başarıyla güncellendi.")

    except Exception as e:
        print(f"Hata: Tarihsel veri analizi ve güncelleme işlemi sırasında bir hata oluştu: {e}")
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        print("Veritabanı bağlantısı kapatıldı.")

if __name__ == '__main__':
    analyze_and_update_data()