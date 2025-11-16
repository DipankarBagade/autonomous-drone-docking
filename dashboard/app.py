"""
Flask web dashboard for monitoring and controlling the docking system.
"""

from flask import Flask, render_template, jsonify, request
import asyncio
import threading
import os

from config import settings

app = Flask(__name__)

# Global state
mission_state = {
    'status': 'IDLE',
    'altitude': 0.0,
    'battery': 100,
    'gps_fix': False,
    'marker_detected': False,
    'mission_logs': []
}


@app.route('/')
def index():
    """Main dashboard page."""
    return render_template('dashboard.html')


@app.route('/api/status')
def get_status():
    """Get current system status."""
    return jsonify(mission_state)


@app.route('/api/start_mission', methods=['POST'])
def start_mission():
    """Start autonomous docking mission."""
    # In real implementation, this would trigger the mission
    mission_state['status'] = 'STARTING'
    mission_state['mission_logs'].append({
        'timestamp': 'now',
        'event': 'Mission start requested'
    })
    return jsonify({'success': True, 'message': 'Mission started'})


@app.route('/api/emergency_stop', methods=['POST'])
def emergency_stop():
    """Emergency stop."""
    mission_state['status'] = 'EMERGENCY_STOP'
    mission_state['mission_logs'].append({
        'timestamp': 'now',
        'event': 'Emergency stop triggered'
    })
    return jsonify({'success': True, 'message': 'Emergency stop activated'})


@app.route('/api/logs')
def get_logs():
    """Get mission logs."""
    return jsonify(mission_state['mission_logs'])


if __name__ == '__main__':
    app.run(
        host=settings.DASHBOARD_HOST,
        port=settings.DASHBOARD_PORT,
        debug=settings.DASHBOARD_DEBUG
    )