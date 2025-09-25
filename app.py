from flask import Flask, render_template, jsonify, request
import pandas as pd
import numpy as np
from datetime import datetime
import os

app = Flask(__name__)

# Load dataset
DATASET_PATH = os.path.join(os.path.dirname(__file__), 'BMTC_Passenger_Traffic_Dataset_Full.csv')
df_buses = pd.read_csv(DATASET_PATH)

# Constants
TRAVEL_TIME_BASE = 20    # Base travel time in minutes
TRAVEL_TIME_PER_BUS = 2  # Additional minutes per bus (you can adjust this as needed)

def get_current_half_hour_slot():
    now = datetime.now()
    minute = 0 if now.minute < 30 else 30
    return now.replace(minute=minute, second=0, microsecond=0)

def estimate_buses(route_no, hour):
    try:
        hour = float(hour)
        route_no = route_no.strip()

        # Filter dataset for route and hour
        entries = df_buses[
            (df_buses['route no'] == route_no) &
            (df_buses['time'] == hour)
        ]

        if entries.empty:
            return {'current_est': 'N/A', 'next_est': 'N/A', 'travel_time': 'N/A'}

        day_columns = [f'day{i}' for i in range(1, 32)]
        avg_buses = entries[day_columns].mean().mean()
        if np.isnan(avg_buses):
            avg_buses = 0

        buses_required = int(np.ceil(avg_buses))
        travel_time = int(TRAVEL_TIME_BASE + buses_required * TRAVEL_TIME_PER_BUS)

        # Estimate for next hour
        next_hour = float((hour + 1) % 24)
        next_entries = df_buses[
            (df_buses['route no'] == route_no) &
            (df_buses['time'] == next_hour)
        ]
        next_avg_buses = next_entries[day_columns].mean().mean() if not next_entries.empty else avg_buses
        if np.isnan(next_avg_buses):
            next_avg_buses = avg_buses
        next_buses_required = int(np.ceil(next_avg_buses))

        return {
            'current_est': buses_required,
            'next_est': next_buses_required,
            'travel_time': f'{travel_time} minutes'
        }
    except Exception as e:
        return {'current_est': 'Error', 'next_est': 'Error', 'travel_time': str(e)}

@app.route('/api/estimate', methods=['POST'])
def get_estimate():
    try:
        data = request.get_json()
        route_no = data.get('routeCode')
        time_str = data.get('time')  # Format: HH:MM

        hour = int(time_str.split(':')[0])
        result = estimate_buses(route_no, hour)

        route_info = df_buses[df_buses['route no'] == route_no][['source', 'destination']].iloc[0].to_dict()
        result.update(route_info)

        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/forecast', methods=['POST'])
def get_forecast():
    try:
        data = request.get_json()
        route_no = data.get('routeCode')

        forecast_data = []
        for hour in range(24):
            est = estimate_buses(route_no, hour)
            forecast_data.append({
                'hour': f'{hour:02d}:00',
                'buses_required': est['current_est'],
                'travel_time': est['travel_time']
            })

        route_info = df_buses[df_buses['route no'] == route_no][['source', 'destination']].iloc[0].to_dict()

        return jsonify({
            'forecast': forecast_data,
            'route_info': route_info
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/index.html')
def index_page():
    return render_template('index.html')

@app.route('/input.html')
def input_page():
    return render_template('input.html')

@app.route('/output.html')
def output_page():
    return render_template('output.html')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
