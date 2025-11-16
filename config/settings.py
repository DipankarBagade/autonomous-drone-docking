"""
Configuration settings for the autonomous drone docking system.
"""

# PX4 Connection Settings
PX4_CONNECTION_URL = "udp://:14540"  # MAVSDK connection string
CONNECTION_TIMEOUT = 60  # seconds

# ArUco Marker Detection Settings
ARUCO_DICT = "DICT_4X4_50"  # ArUco dictionary type
MARKER_ID = 0  # ID of the landing pad marker
MARKER_SIZE = 0.5  # meters (50cm marker)

# Camera Settings (Gazebo defaults)
CAMERA_TOPIC = "/camera/image_raw"  # ROS topic for camera feed
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FOV = 1.5708  # 90 degrees in radians

# Camera Calibration Matrix (estimated for Gazebo)
CAMERA_MATRIX = [
    [530.0, 0.0, 320.0],
    [0.0, 530.0, 240.0],
    [0.0, 0.0, 1.0]
]

DIST_COEFFS = [0.0, 0.0, 0.0, 0.0, 0.0]

# Landing Controller Settings
TAKEOFF_ALTITUDE = 10.0  # meters
APPROACH_ALTITUDE = 8.0  # meters
DESCENT_RATE = 0.5  # m/s
LATERAL_SPEED = 0.3  # m/s for position corrections
LANDING_THRESHOLD = 0.3  # meters - land when this close to target

# Position Control Gains (PID-like)
KP_HORIZONTAL = 0.5  # Proportional gain for horizontal control
KP_YAW = 1.0  # Proportional gain for yaw control

# Vision-based Landing Thresholds
MARKER_DETECTION_TIMEOUT = 5.0  # seconds
MIN_MARKER_AREA = 100  # pixels - minimum marker size to trust
CENTER_TOLERANCE = 50  # pixels - how close to center is "centered"

# Safety Settings
MAX_HORIZONTAL_VELOCITY = 2.0  # m/s
MAX_DESCENT_VELOCITY = 1.0  # m/s
FAILSAFE_ALTITUDE = 2.0  # meters - minimum safe altitude
EMERGENCY_LAND_VELOCITY = 0.3  # m/s

# Mission Settings
MISSION_WAYPOINTS = [
    # (lat, lon, alt) - relative to home
    (0.0, 0.0, 10.0),  # Takeoff point
]

# Logging Settings
LOG_DIRECTORY = "./logs"
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR

# Flask Dashboard Settings
DASHBOARD_HOST = "0.0.0.0"
DASHBOARD_PORT = 5000
DASHBOARD_DEBUG = True

# Simulation Settings
SIMULATION_MODE = True
USE_GAZEBO_CAMERA = True  # False to use OpenCV test images