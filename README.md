# AI-Based Anomaly Detection & Automated Response System for Cyber Defense

![Python](https://img.shields.io/badge/Python-3.x-blue)
![Machine Learning](https://img.shields.io/badge/Machine%20Learning-Ensemble%20Models-green)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-red)
![Status](https://img.shields.io/badge/Project-Active-brightgreen)

An **AI-powered cyber defense monitoring system** that detects abnormal patterns in system or network activity using **ensemble machine learning models** and automated response system that logs anomalies and security events in a Supabase database.

The system also provides a **real-time monitoring dashboard built with Streamlit** to visualize anomalies, alerts, and system activity.

---

# Project Overview

Cyber threats often remain hidden inside large volumes of system or network activity data. This project builds an **intelligent anomaly detection system** that continuously analyzes activity data, identifies suspicious behavior, and automatically initiates defensive responses.

By combining **ensemble machine learning models with automated response workflows**, the system improves threat detection accuracy while enabling faster incident response.

---

# Dataset Description

The system uses a **cybersecurity activity dataset** containing system or network behavior metrics used to detect abnormal activity.

Typical features include:

* Network traffic statistics
* System resource usage
* Login or access patterns
* Protocol activity
* Connection duration
* Packet statistics

These features help machine learning models learn **normal system behavior** and detect deviations that indicate potential security threats.

Dataset preprocessing steps include:

* Handling missing values
* Feature scaling and normalization
* Feature engineering for anomaly detection
* Data splitting for training and evaluation

---

# System Architecture

```mermaid
flowchart LR

A[System / Network Activity Data] --> B[Data Preprocessing]
B --> C[Feature Engineering & Scaling]

C --> D1[Random Forest Model]
C --> D2[XGBoost Model]
C --> D3[Isolation Forest Model]

D1 --> E[Ensemble Anomaly Detection]
D2 --> E
D3 --> E

E --> F{Anomaly Detected}

F -->|Yes| G[Automated Response System]
G --> H[Log Event to Database]
G --> I[Trigger Security Action]

F -->|No| J[Continue Monitoring]

H --> K[Streamlit Monitoring Dashboard]
I --> K
J --> K
```

The architecture shows how system activity flows through preprocessing, machine learning models, and an automated response system, with results visualized through a monitoring dashboard.

---

# Dashboard Screenshots

### Login Window 
<img width="1738" height="754" alt="Screenshot 2025-10-08 014324" src="https://github.com/user-attachments/assets/40fcfb59-92a3-494a-8c30-6f6532eb256d" />

### Detected Anomalies Dashboard

<img width="1868" height="878" alt="Screenshot 2025-10-08 010243" src="https://github.com/user-attachments/assets/7e3ca7ee-89f6-4d63-aec0-5dd62934f7dd" />
<img width="1732" height="850" alt="Screenshot 2025-10-08 012320" src="https://github.com/user-attachments/assets/1728d4c3-5aea-4789-9479-8c7d0451e2d7" />

### Supabase Database

<img width="1758" height="778" alt="Screenshot 2025-10-09 231712" src="https://github.com/user-attachments/assets/a9c70a26-1cfb-4f27-be0f-f1c560d8e054" />

 ### Anomaly Detection
 
<img width="1008" height="462" alt="Screenshot 2025-10-08 011256" src="https://github.com/user-attachments/assets/258ddb4a-6298-491d-80ef-6edeec80fecd" />
---

# Key Features

• Ensemble anomaly detection using **Random Forest, XGBoost, and Isolation Forest**

• Achieved approximately **96% detection accuracy with only 4 false positives**

• **Automated response system** that logs anomalies and triggers defensive actions

• **Real-time monitoring dashboard** built with Streamlit

• **Data preprocessing and feature engineering pipeline** for improved model performance

• **Continuous monitoring workflow** implemented using Python automation

• Automated response system that logs anomalies and security events in a Supabase database

---

# Tech Stack

### Programming

* Python

### Machine Learning

* Scikit-learn
* XGBoost
* Isolation Forest

### Data Processing

* Pandas
* NumPy

### Visualization / Dashboard

* Streamlit
* Matplotlib
* Seaborn

### Tools
* Supabase (Database and event logging) 
* Git & GitHub
* SQL / Database logging

---

# System Workflow

1. **Data Collection**

   System or network activity data is collected for monitoring.

2. **Data Preprocessing**

   Data cleaning, normalization, and feature engineering.

3. **Model Training**

   Multiple anomaly detection models are trained and evaluated.

4. **Ensemble Detection**

   Model predictions are combined to improve detection performance.

5. Automated Response System

When an anomaly is detected, the system automatically logs the event in a Supabase database and triggers predefined response actions for further monitoring and analysis.

6. **Monitoring Dashboard**

   Streamlit dashboard displays anomalies and system activity in real time.

---

# Results

• Detection Accuracy: **~96%**
• False Positives: **4**
• Real-time anomaly monitoring through dashboard
• Automated logging and response to detected threats

---

# Project Structure

```
ai-anomaly-detection-cyber-defense
│
├── data
├── models
├── notebooks
├── src
│   ├── preprocessing.py
│   ├── anomaly_detection.py
│   ├── automated_response.py
│
├── app
│   └── streamlit_dashboard.py
│
├── images
│   ├── dashboard_main.png
│   ├── anomaly_detection.png
│   └── model_results.png
│
├── requirements.txt
└── README.md
```

---

# Installation

Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-anomaly-detection-cyber-defense.git
cd ai-anomaly-detection-cyber-defense
```

Install dependencies

```bash
pip install -r requirements.txt
```

Run the Streamlit dashboard

```bash
streamlit run app/streamlit_dashboard.py
```
---




