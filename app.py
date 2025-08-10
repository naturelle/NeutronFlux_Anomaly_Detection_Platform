import pyodbc
from flask import Flask, jsonify, request, render_template
from datetime import datetime, timedelta
import pandas as pd
import joblib

# --- Flask Uygulaması Tanımlama ---
app = Flask(__name__)

# --- MS SQL Server Bağlantı Bilgileri ---
SERVER = r'EBRU-BILGISAYAR\SQLEXPRESS'
DATABASE = 'NFMS'
cnxn_str = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"Trusted_Connection=yes;"
)

# --- Model Yükleme ---
# Uygulama başlatıldığında modeli bir kez yükle
try:
    anomaly_model = joblib.load('isolation_forest_model.pkl')
    print("Isolation Forest modeli başarıyla yüklendi.")
except FileNotFoundError:
    print("Hata: 'isolation_forest_model.pkl' dosyası bulunamadı. Lütfen önce `train_model.py` dosyasını çalıştırın.")
    anomaly_model = None
except Exception as e:
    print(f"Model yüklenirken beklenmedik bir hata oluştu: {e}")
    anomaly_model = None

# --- Veritabanı Bağlantısı ---
def get_db_connection():
    try:
        conn = pyodbc.connect(cnxn_str)
        return conn
    except pyodbc.Error as ex:
        sqlstate = ex.args[0]
        print(f"Veritabanı bağlantı hatası: {ex}. SQLSTATE: {sqlstate}")
        return None

# --- API Uç Noktaları ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/sensordata', methods=['GET'])
def get_sensor_data():
    sensor_id = request.args.get('sensor_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # Yeni eklendi: Veriyi sınırlama. Varsayılan olarak 200 satır
    limit = request.args.get('limit', default=200, type=int) 

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Veritabanı bağlantısı hatası"}), 500

    cursor = conn.cursor()
    query = "SELECT DataID, SensorID, Timestamp, NeutronFlux, IsAnomaly, AnomalyScore FROM SensorData WHERE 1=1"
    params = []

    if sensor_id:
        query += " AND SensorID = ?"
        params.append(sensor_id)
    if start_date:
        query += " AND Timestamp >= ?"
        params.append(start_date)
    if end_date:
        query += " AND Timestamp <= ?"
        params.append(end_date)

    query += " ORDER BY Timestamp DESC"
    
    # Yeni eklendi: Sorguyu sınırlama
    query += f" OFFSET 0 ROWS FETCH NEXT {limit} ROWS ONLY;"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    
    # Verileri eski tarihten yeniye doğru sıralamak için ters çevir
    rows = rows[::-1]

    data = [
        {"DataID": row.DataID, "SensorID": row.SensorID, "Timestamp": str(row.Timestamp), "NeutronFlux": row.NeutronFlux, "IsAnomaly": row.IsAnomaly, "AnomalyScore": row.AnomalyScore}
        for row in rows
    ]

    conn.close()
    return jsonify(data)
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"error": "Veritabanı bağlantısı kurulamadı."}), 500

        cursor = conn.cursor()

        sensor_id = request.args.get('sensor_id')
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')

        query = "SELECT DataID, SensorID, Timestamp, NeutronFlux, IsAnomaly, AnomalyScore, PredictedByModel FROM SensorData WHERE 1=1"
        params = []

        if sensor_id:
            query += " AND SensorID = ?"
            params.append(sensor_id)
        
        if start_date_str:
            query += " AND Timestamp >= ?"
            params.append(start_date_str)

        if end_date_str:
            end_date_obj = datetime.strptime(end_date_str, '%Y-%m-%d')
            end_date_inclusive = end_date_obj + timedelta(days=1)
            query += " AND Timestamp < ?"
            params.append(end_date_inclusive.strftime('%Y-%m-%d %H:%M:%S'))

        query += " ORDER BY Timestamp ASC"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        sensor_data_list = []
        for row in rows:
            sensor_data_list.append({
                "DataID": row.DataID,
                "SensorID": row.SensorID,
                "Timestamp": row.Timestamp.isoformat(),
                "NeutronFlux": float(row.NeutronFlux),
                "IsAnomaly": bool(row.IsAnomaly),
                "AnomalyScore": float(row.AnomalyScore) if row.AnomalyScore is not None else None,
                "PredictedByModel": row.PredictedByModel
            })

        return jsonify(sensor_data_list), 200

    except Exception as e:
        print(f"Flask API'sinde bir hata oluştu: {e}")
        return jsonify({"error": "Sunucu tarafında bir hata oluştu.", "details": str(e)}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@app.route('/api/anomalies', methods=['GET'])
def get_anomalies():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"error": "Veritabanı bağlantısı kurulamadı."}), 500

        cursor = conn.cursor()
        query = "SELECT DataID, SensorID, Timestamp, NeutronFlux, IsAnomaly, AnomalyScore, PredictedByModel FROM SensorData WHERE IsAnomaly = 1 ORDER BY Timestamp DESC"
        cursor.execute(query)
        rows = cursor.fetchall()

        anomalies_list = []
        for row in rows:
            anomalies_list.append({
                "DataID": row.DataID,
                "SensorID": row.SensorID,
                "Timestamp": row.Timestamp.isoformat(),
                "NeutronFlux": float(row.NeutronFlux),
                "IsAnomaly": bool(row.IsAnomaly),
                "AnomalyScore": float(row.AnomalyScore) if row.AnomalyScore is not None else None,
                "PredictedByModel": row.PredictedByModel
            })
        
        return jsonify(anomalies_list), 200
    
    except Exception as e:
        print(f"Anomali verisi alınırken bir hata oluştu: {e}")
        return jsonify({"error": "Sunucu tarafında bir hata oluştu."}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@app.route('/api/predict_anomaly', methods=['POST'])
def predict_anomaly():
    if anomaly_model is None:
        return jsonify({"error": "Anomali tespiti modeli yüklü değil."}), 503

    try:
        data = request.json
        if not data or 'neutron_flux' not in data or 'sensor_id' not in data:
            return jsonify({"error": "Gereken veriler eksik: 'neutron_flux' ve 'sensor_id'."}), 400

        # Gelen veriyi float'a dönüştürerek bir pandas DataFrame'e yerleştir
        try:
            flux_value = float(data['neutron_flux'])
            input_data = pd.DataFrame([{'Neutron_Flux': flux_value}]) # Sütun adını büyük harfle başlattık
        except ValueError:
            return jsonify({"error": "Geçersiz 'neutron_flux' değeri. Sayısal olmalı."}), 400
        
        # Modeli kullanarak anomali skoru ve tahminini yap
        anomaly_score = anomaly_model.decision_function(input_data[['Neutron_Flux']])[0] # Burayı da güncelledik
        prediction = anomaly_model.predict(input_data[['Neutron_Flux']])[0] # Burayı da güncelledik
        is_anomaly = 1 if prediction == -1 else 0

        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            if conn is None:
                return jsonify({"error": "Veritabanı bağlantısı kurulamadı."}), 500
            
            cursor = conn.cursor()
            
            insert_query = """
            INSERT INTO SensorData (SensorID, Timestamp, NeutronFlux, IsAnomaly, AnomalyScore, PredictedByModel)
            VALUES (?, ?, ?, ?, ?, ?)
            """
            
            cursor.execute(
                insert_query,
                (
                    data['sensor_id'],
                    datetime.now(),
                    flux_value,
                    is_anomaly,
                    anomaly_score,
                    "IsolationForest_v1"
                )
            )
            conn.commit()
            
            return jsonify({
                "message": "Veri kaydedildi ve anomali tespiti yapıldı.",
                "sensor_id": data['sensor_id'],
                "neutron_flux": flux_value,
                "is_anomaly": is_anomaly,
                "anomaly_score": anomaly_score
            }), 201

        except Exception as e:
            print(f"Veritabanı kaydetme hatası: {e}")
            if conn: conn.rollback()
            return jsonify({"error": "Veri kaydedilirken bir hata oluştu.", "details": str(e)}), 500
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    except Exception as e:
        print(f"API isteği işlenirken bir hata oluştu: {e}")
        return jsonify({"error": "İstek işlenirken bir hata oluştu.", "details": str(e)}), 500
    if anomaly_model is None:
        return jsonify({"error": "Anomali tespiti modeli yüklü değil. Uygulamayı başlatmadan önce `train_model.py` dosyasını çalıştırdığınızdan emin olun."}), 503

    try:
        data = request.json
        if not data or 'neutron_flux' not in data or 'sensor_id' not in data:
            return jsonify({"error": "Gereken veriler eksik: 'neutron_flux' ve 'sensor_id'."}), 400

        # Gelen veriyi bir pandas DataFrame'e dönüştür ve sütun adını modelin beklediği gibi yap
        input_data = pd.DataFrame([{'neutron_flux': data['neutron_flux']}])
        
        # Modeli kullanarak anomali skoru ve tahminini yap
        anomaly_score = anomaly_model.decision_function(input_data[['neutron_flux']])[0]
        prediction = anomaly_model.predict(input_data[['neutron_flux']])[0]
        is_anomaly = 1 if prediction == -1 else 0

        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            if conn is None:
                return jsonify({"error": "Veritabanı bağlantısı kurulamadı."}), 500
            
            cursor = conn.cursor()
            
            insert_query = """
            INSERT INTO SensorData (SensorID, Timestamp, NeutronFlux, IsAnomaly, AnomalyScore, PredictedByModel)
            VALUES (?, ?, ?, ?, ?, ?)
            """
            
            cursor.execute(
                insert_query,
                (
                    data['sensor_id'],
                    datetime.now(),
                    data['neutron_flux'],
                    is_anomaly,
                    anomaly_score,
                    "IsolationForest_v1"
                )
            )
            conn.commit()
            
            return jsonify({
                "message": "Veri kaydedildi ve anomali tespiti yapıldı.",
                "sensor_id": data['sensor_id'],
                "neutron_flux": data['neutron_flux'],
                "is_anomaly": is_anomaly,
                "anomaly_score": anomaly_score
            }), 201

        except Exception as e:
            print(f"Veritabanı kaydetme hatası: {e}")
            if conn: conn.rollback()
            return jsonify({"error": "Veri kaydedilirken bir hata oluştu."}), 500
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    except Exception as e:
        print(f"API isteği işlenirken bir hata oluştu: {e}")
        return jsonify({"error": "İstek işlenirken bir hata oluştu."}), 500
    if anomaly_model is None:
        return jsonify({"error": "Anomali tespiti modeli yüklü değil. Uygulamayı başlatmadan önce `train_model.py` dosyasını çalıştırdığınızdan emin olun."}), 503

    try:
        data = request.json
        if not data or 'neutron_flux' not in data or 'sensor_id' not in data:
            return jsonify({"error": "Gereken veriler eksik: 'neutron_flux' ve 'sensor_id'."}), 400

        input_df = pd.DataFrame([data])
        
        anomaly_score = anomaly_model.decision_function(input_df[['neutron_flux']])[0]
        prediction = anomaly_model.predict(input_df[['neutron_flux']])[0]
        is_anomaly = 1 if prediction == -1 else 0

        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            if conn is None:
                return jsonify({"error": "Veritabanı bağlantısı kurulamadı."}), 500
            
            cursor = conn.cursor()
            
            insert_query = """
            INSERT INTO SensorData (SensorID, Timestamp, NeutronFlux, IsAnomaly, AnomalyScore, PredictedByModel)
            VALUES (?, ?, ?, ?, ?, ?)
            """
            
            cursor.execute(
                insert_query,
                (
                    data['sensor_id'],
                    datetime.now(),
                    data['neutron_flux'],
                    is_anomaly,
                    anomaly_score,
                    "IsolationForest_v1"
                )
            )
            conn.commit()
            
            return jsonify({
                "message": "Veri kaydedildi ve anomali tespiti yapıldı.",
                "sensor_id": data['sensor_id'],
                "neutron_flux": data['neutron_flux'],
                "is_anomaly": is_anomaly,
                "anomaly_score": anomaly_score
            }), 201

        except Exception as e:
            print(f"Veritabanı kaydetme hatası: {e}")
            if conn: conn.rollback()
            return jsonify({"error": "Veri kaydedilirken bir hata oluştu."}), 500
        finally:
            if cursor: cursor.close()
            if conn: conn.close()



    except Exception as e:
        print(f"API isteği işlenirken bir hata oluştu: {e}")
        return jsonify({"error": "İstek işlenirken bir hata oluştu."}), 500

if __name__ == '__main__':
    app.run(debug=True)