# NeutronFlux_Anomaly_Detection_Platform
A real-time platform to detect anomalies in Neutron Flux sensor data
# Reactor Neutron Flux Anomaly Detection Platform

<img width="1098" height="1138" alt="Ekran Görüntüsü (77)" src="https://github.com/user-attachments/assets/6f0be407-3757-4e17-9e6c-1acd0292d030" />


## Project Overview

This project is a real-time anomaly detection platform for monitoring neutron flux data from a nuclear reactor. It is designed to simulate a live data stream from multiple sensors, analyze this data using a machine learning model, and visualize the results on a dynamic web dashboard. The system provides immediate alerts for detected anomalies, enabling proactive monitoring and maintenance.

### Key Features

* **Live Data Simulation:** A Python script simulates a continuous stream of neutron flux data from multiple sensors.
* **Real-time Anomaly Detection:** A pre-trained Isolation Forest model is used to detect anomalies in the incoming data stream in real-time.
* **Data Persistence:** Sensor data and anomaly detection results are stored in a Microsoft SQL Server database.
* **Dynamic Dashboard:** A Flask-based web application with a responsive dashboard for visualizing sensor data and detected anomalies.
* **Interactive Visualization:** Utilizes Chart.js for graphical representation of historical and live data, with clear markers for anomalies.

## Technology Stack

* **Backend:** Python, Flask
* **Machine Learning:** scikit-learn (Isolation Forest)
* **Database:** Microsoft SQL Server
* **Frontend:** HTML, CSS, JavaScript, Chart.js

## Getting Started

Follow these steps to set up and run the project locally.

### Prerequisites

* Python 3.x
* Pip (Python package installer)
* Microsoft SQL Server instance
* ODBC Driver for SQL Server (to connect Python with the database)

### Installation

1.  **Clone the repository:**
    ```bash
    git clone [https://github.com/naturelle/NeutronFlux_Anomaly_Detection_Platform.git](https://github.com/naturelle/NeutronFlux_Anomaly_Detection_Platform.git)
    cd NeutronFlux_Anomaly_Detection_Platform
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python -m venv venv
    # On Windows:
    .\venv\Scripts\activate
    # On macOS/Linux:
    source venv/bin/activate
    ```

3.  **Install the required packages:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Set up the database:**
    * Ensure your MS SQL Server instance is running.
    * Create a database named `NFMS`.
    * Run the provided SQL script to create the `SensorData` table. (Note: A script for this is not provided, you will need to create the table manually.)

### Running the Application

1.  **Train the Anomaly Detection Model:**
    ```bash
    python train_model.py
    ```
    This script generates mock data, trains the Isolation Forest model, and saves it as `isolation_forest_model.joblib`.

2.  **Populate the Database with Historical Data:**
    ```bash
    python populate_database.py
    ```
    This script populates your database with a larger set of mock data to simulate historical records.

3.  **Start the Flask Server:**
    ```bash
    python app.py
    ```
    The web server will start, and you can access the dashboard at `http://127.0.0.1:5000`.

4.  **Start the Live Data Feeder:**
    Open a **new terminal window** and run the live data feeder script.
    ```bash
    python live_data_feeder.py
    ```
    This script will continuously send new data to your application's API, allowing you to see real-time updates and anomaly detections on the dashboard.

## Contributing

We welcome contributions! Please feel free to open issues or submit pull requests.

## License

This project is licensed under the MIT License.
