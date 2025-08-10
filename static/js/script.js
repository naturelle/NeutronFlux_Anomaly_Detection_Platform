document.addEventListener('DOMContentLoaded', function() {
    const sensorSelect = document.getElementById('sensor-select');
    const totalSensorsEl = document.getElementById('total-sensors');
    const recentAnomaliesEl = document.getElementById('recent-anomalies');
    const avgFluxEl = document.getElementById('avg-flux');
    const anomaliesTableBody = document.querySelector('#anomalies-table tbody');
    const resetZoomBtn = document.getElementById('reset-zoom-btn');
    let neutronFluxChart; // Chart.js grafiği için değişken

    // Modal elementleri
    const anomalyDetailModal = document.getElementById('anomalyDetailModal');
    const closeButton = document.querySelector('.close-button');
    const detailDataId = document.getElementById('detail-data-id');
    const detailSensorId = document.getElementById('detail-sensor-id');
    const detailTimestamp = document.getElementById('detail-timestamp');
    const detailNeutronFlux = document.getElementById('detail-neutron-flux');
    const detailIsAnomaly = document.getElementById('detail-is-anomaly');
    const detailAnomalyScore = document.getElementById('detail-anomaly-score');
    const detailPredictedByModel = document.getElementById('detail-predicted-by-model');

    const startDateInput = document.getElementById('start-date');
    const endDateInput = document.getElementById('end-date');
    const applyFiltersBtn = document.getElementById('apply-filters-btn');

    // API'den veri çekme fonksiyonu
    async function fetchData(endpoint, params = {}) {
        const url = new URL(`http://127.0.0.1:5000/api/${endpoint}`);
        Object.keys(params).forEach(key => url.searchParams.append(key, params[key]));
        try {
            const response = await fetch(url);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error(`Data fetching error (${endpoint}):`, error);
            return null;
        }
    }

    // Sensör ID'lerini yükleme
    async function loadSensorIDs() {
        const allData = await fetchData('sensordata');
        if (allData) {
            const uniqueSensorIDs = [...new Set(allData.map(item => item.SensorID))];
            uniqueSensorIDs.forEach(sensorId => {
                const option = document.createElement('option');
                option.value = sensorId;
                option.textContent = sensorId;
                sensorSelect.appendChild(option);
            });
            if (uniqueSensorIDs.length > 0) {
                sensorSelect.value = uniqueSensorIDs[0];
            }
            totalSensorsEl.textContent = uniqueSensorIDs.length;
        } else {
            totalSensorsEl.textContent = 'No Data';
        }
    }

    // Sensör verilerini yükleme ve grafiği güncelleme
// Sensör verilerini yükleme ve grafiği güncelleme
async function loadSensorData(sensorId, startDate = null, endDate = null, limit = 200) {
    const params = { sensor_id: sensorId, limit: limit };
    if (startDate) params.start_date = startDate;
    if (endDate) params.end_date = endDate;
    
    const sensorData = await fetchData('sensordata', params);
    
    if (sensorData) {
        const labels = sensorData.map(item => new Date(item.Timestamp).toLocaleString());
        const neutronFluxValues = sensorData.map(item => item.NeutronFlux);
        
        // Anomali noktaları için yeni bir veri seti oluşturma
        const anomalyPoints = sensorData.map(item => item.IsAnomaly ? item.NeutronFlux : null);

        // Anomali noktalarını vurgulamak için nokta ayarları
        const pointRadius = sensorData.map(item => item.IsAnomaly ? 5 : 2);
        const pointBackgroundColor = sensorData.map(item => item.IsAnomaly ? 'rgba(255, 99, 132, 1)' : 'rgba(75, 192, 192, 1)');

        if (neutronFluxChart) {
            neutronFluxChart.destroy();
        }

        const ctx = document.getElementById('neutronFluxChart').getContext('2d');
        neutronFluxChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Nötron Akısı Değeri',
                    data: neutronFluxValues,
                    borderColor: 'rgb(75, 192, 192)',
                    backgroundColor: 'rgba(75, 192, 192, 0.1)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: true,
                    pointRadius: pointRadius,
                    pointBackgroundColor: pointBackgroundColor
                }, {
                    label: 'Anomali',
                    data: anomalyPoints,
                    borderColor: 'rgba(255, 99, 132, 1)',
                    backgroundColor: 'rgba(255, 99, 132, 1)',
                    borderWidth: 0,
                    pointRadius: 6,
                    pointBackgroundColor: 'rgba(255, 99, 132, 1)',
                    showLine: false,
                    pointStyle: 'circle'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: {
                        type: 'category',
                        title: {
                            display: true,
                            text: 'Zaman'
                        },
                        ticks: {
                            maxRotation: 45,
                            minRotation: 45,
                            autoSkip: true,
                            maxTicksLimit: 8,
                            callback: function(value, index, values) {
                                const date = new Date(value);
                                return `${(date.getMonth() + 1).toString().padStart(2, '0')}-${date.getDate().toString().padStart(2, '0')} ${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`;
                            }
                        }
                    },
                    y: {
                        title: {
                            display: true,
                            text: 'Nötron Akısı'
                        }
                    }
                },
                plugins: {
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                let label = context.dataset.label || '';
                                if (label) {
                                    label += ': ';
                                }
                                if (context.parsed.y !== null) {
                                    label += context.parsed.y.toFixed(2);
                                }
                                if (context.dataset.label === 'Anomali') {
                                    const originalItem = sensorData.find(item => item.NeutronFlux === context.parsed.y);
                                    if (originalItem && originalItem.AnomalyScore !== null) {
                                        label += ` (Score: ${originalItem.AnomalyScore.toFixed(4)})`;
                                    }
                                }
                                return label;
                            }
                        },
                    },
                    zoom: {
                        pan: {
                            enabled: true,
                            mode: 'x',
                        },
                        zoom: {
                            wheel: {
                                enabled: true,
                            },
                            pinch: {
                                enabled: true
                            },
                            mode: 'x',
                        }
                    }
                }
            }
        });
        const sumFlux = neutronFluxValues.reduce((a, b) => a + b, 0);
        avgFluxEl.textContent = (sumFlux / neutronFluxValues.length).toFixed(2);
    } else {
        if (neutronFluxChart) {
            neutronFluxChart.destroy();
        }
        avgFluxEl.textContent = 'No Data';
    }
}

    // Son anomali raporlarını yükleme
    async function loadAnomalies() {
        const anomalies = await fetchData('anomalies');
        anomaliesTableBody.innerHTML = '';

        if (anomalies && anomalies.length > 0) {
            const oneDayAgo = new Date(Date.now() - 24 * 60 * 60 * 1000);
            const recentCount = anomalies.filter(a => new Date(a.Timestamp) >= oneDayAgo).length;
            recentAnomaliesEl.textContent = recentCount;

            anomalies.forEach(anomaly => {
                const row = anomaliesTableBody.insertRow();
                row.insertCell(0).textContent = new Date(anomaly.Timestamp).toLocaleString();
                row.insertCell(1).textContent = anomaly.SensorID;
                row.insertCell(2).textContent = anomaly.NeutronFlux.toFixed(2);
                row.insertCell(3).textContent = anomaly.AnomalyScore ? anomaly.AnomalyScore.toFixed(4) : 'N/A';

                row.addEventListener('click', () => openModal(anomaly));
            });
        } else {
            recentAnomaliesEl.textContent = '0';
            const row = anomaliesTableBody.insertRow();
            const cell = row.insertCell(0);
            cell.colSpan = 4;
            cell.textContent = 'Henüz tespit edilmiş anomali yok.';
            cell.style.textAlign = 'center';
        }
    }

    // Modalı açma fonksiyonu
    function openModal(anomaly) {
        detailDataId.textContent = anomaly.DataID;
        detailSensorId.textContent = anomaly.SensorID;
        detailTimestamp.textContent = new Date(anomaly.Timestamp).toLocaleString();
        detailNeutronFlux.textContent = anomaly.NeutronFlux.toFixed(2);
        detailIsAnomaly.textContent = anomaly.IsAnomaly ? 'Evet' : 'Hayır';
        detailAnomalyScore.textContent = anomaly.AnomalyScore ? anomaly.AnomalyScore.toFixed(4) : 'N/A';
        detailPredictedByModel.textContent = anomaly.PredictedByModel || 'Bilinmiyor';
        anomalyDetailModal.style.display = 'flex';
    }

    // Modalı kapatma fonksiyonu
    function closeModal() {
        anomalyDetailModal.style.display = 'none';
    }

    closeButton.addEventListener('click', closeModal);

    window.addEventListener('click', function(event) {
        if (event.target == anomalyDetailModal) {
            closeModal();
        }
    });
    
    // Verileri ilk yükleme ve olay dinleyicileri
    loadSensorIDs().then(() => {
        const selectedSensor = sensorSelect.value;
        loadSensorData(selectedSensor);
        loadAnomalies();
    });

    sensorSelect.addEventListener('change', (event) => {
        const selectedSensor = event.target.value;
        const startDate = startDateInput.value;
        const endDate = endDateInput.value;
        loadSensorData(selectedSensor, startDate, endDate);
    });

    applyFiltersBtn.addEventListener('click', () => {
        const selectedSensor = sensorSelect.value;
        const startDate = startDateInput.value;
        const endDate = endDateInput.value;
        loadSensorData(selectedSensor, startDate, endDate);
    });

    resetZoomBtn.addEventListener('click', () => {
        if (neutronFluxChart) {
            neutronFluxChart.resetZoom();
        }
    });

});