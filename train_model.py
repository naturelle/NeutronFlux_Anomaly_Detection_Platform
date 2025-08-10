import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.ensemble import IsolationForest
import joblib  # Modeli kaydetmek ve yüklemek için kullanılır

# --- Mock Veri Oluşturma Fonksiyonları ---
# (Bu fonksiyonlar mock veriyi yeniden oluşturmak için mevcut kodunuzdan alınmıştır)
def create_base_sensor_data(sensor_id, start_date, end_date, interval_minutes, base_mean, base_std):
    timestamps = pd.date_range(start=start_date, end=end_date, freq=f'{interval_minutes}T')[:-1]
    neutron_flux = np.random.normal(loc=base_mean, scale=base_std, size=len(timestamps))
    df = pd.DataFrame({
        'Sensor_ID': sensor_id,
        'Timestamp': timestamps,
        'Neutron_Flux': neutron_flux
    })
    return df

def add_anomalies_to_sensor_data(df, anomaly_type, **kwargs):
    df_copy = df.copy()
    df_copy['Is_Anomaly'] = 0
    start_date = df_copy['Timestamp'].min()
    end_date = df_copy['Timestamp'].max()
    start_offset = kwargs.get('start_day_offset', 0)
    duration_hours = kwargs.get('duration_hours', 1)
    anomaly_start_time = start_date + timedelta(days=start_offset)
    anomaly_end_time = anomaly_start_time + timedelta(hours=duration_hours)

    if anomaly_type == 'sudden_drop':
        drop_factor = kwargs.get('drop_factor', 0.5)
        df_copy.loc[(df_copy['Timestamp'] >= anomaly_start_time) & (df_copy['Timestamp'] < anomaly_end_time), 'Neutron_Flux'] *= drop_factor
        df_copy.loc[(df_copy['Timestamp'] >= anomaly_start_time) & (df_copy['Timestamp'] < anomaly_end_time), 'Is_Anomaly'] = 1
    elif anomaly_type == 'slow_drift':
        drift_rate = kwargs.get('drift_rate', -0.05)
        indices = df_copy.loc[(df_copy['Timestamp'] >= anomaly_start_time) & (df_copy['Timestamp'] < anomaly_end_time)].index
        for i, idx in enumerate(indices):
            drift_amount = i * (drift_rate / len(indices))
            df_copy.loc[idx, 'Neutron_Flux'] += df_copy.loc[idx, 'Neutron_Flux'] * drift_amount
        df_copy.loc[indices, 'Is_Anomaly'] = 1
    elif anomaly_type == 'flatline':
        flatline_value = kwargs.get('flatline_value', df_copy['Neutron_Flux'].mean())
        df_copy.loc[(df_copy['Timestamp'] >= anomaly_start_time) & (df_copy['Timestamp'] < anomaly_end_time), 'Neutron_Flux'] = flatline_value
        df_copy.loc[(df_copy['Timestamp'] >= anomaly_start_time) & (df_copy['Timestamp'] < anomaly_end_time), 'Is_Anomaly'] = 1
    
    return df_copy

# --- Mock veriyi oluştur ---
sensor_ids = ['KKS_001', 'KKS_002', 'KKS_003']
start_datetime_full = datetime(2023, 1, 1)
end_datetime_full = datetime(2023, 1, 21)
interval_minutes = 5
base_flux_mean = 200
base_flux_std = 10

all_data_frames = []
for sensor_id in sensor_ids:
    df = create_base_sensor_data(
        sensor_id,
        start_datetime_full,
        end_datetime_full,
        interval_minutes,
        base_flux_mean,
        base_flux_std
    )
    all_data_frames.append(df)

all_data_frames[0] = add_anomalies_to_sensor_data(all_data_frames[0], 'sudden_drop', start_day_offset=4, duration_hours=8, drop_factor=0.2)
all_data_frames[1] = add_anomalies_to_sensor_data(all_data_frames[1], 'slow_drift', start_day_offset=7, duration_hours=24, drift_rate=-0.08)
all_data_frames[2] = add_anomalies_to_sensor_data(all_data_frames[2], 'flatline', start_day_offset=10, duration_hours=6, flatline_value=150.0)

mock_df = pd.concat(all_data_frames).sort_values(by=['Sensor_ID', 'Timestamp']).reset_index(drop=True)

# --- Modeli Eğitme ve Kaydetme ---
print("Isolation Forest model eğitiliyor...")
model = IsolationForest(contamination='auto', random_state=42)
features = ['Neutron_Flux']
model.fit(mock_df[features])

# Modeli bir dosyaya kaydet
model_filename = 'isolation_forest_model.pkl'
joblib.dump(model, model_filename)
print(f"Model başarıyla '{model_filename}' dosyasına kaydedildi.")

# Eğitilmiş model ile anomali tespiti yapma (isteğe bağlı)
# mock_df['Anomaly_Score'] = model.decision_function(mock_df[features])
# mock_df['Predicted_Anomaly'] = model.predict(mock_df[features])
# print("İlk 5 anomali tahmini:")
# print(mock_df[['Neutron_Flux', 'Anomaly_Score', 'Predicted_Anomaly']].head())