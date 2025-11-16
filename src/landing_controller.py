"""
Precision landing controller using vision-based guidance.
"""

import asyncio
import logging
import time
from config import settings
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
logging.basicConfig(level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)


class LandingController:
    """Precision landing controller using ArUco marker detection."""
    
    def __init__(self, drone_controller, vision_system):
        self.drone = drone_controller
        self.vision = vision_system
        self.landing_active = False
        self.mission_log = []
        
    async def execute_precision_landing(self, get_camera_frame):
        """
        Execute precision landing sequence.
        get_camera_frame: async function that returns current camera frame
        """
        logger.info("Starting precision landing sequence...")
        self.landing_active = True
        self.mission_log.append({"time": time.time(), "event": "Landing started"})
        
        try:
            # Phase 1: Search and approach
            logger.info("Phase 1: Searching for marker...")
            marker_found = await self._search_for_marker(get_camera_frame)
            
            if not marker_found:
                logger.error("Marker not found during search phase")
                self.mission_log.append({"time": time.time(), "event": "Marker not found", "status": "FAILED"})
                await self.drone.land()
                return False
                
            # Phase 2: Center above marker
            logger.info("Phase 2: Centering above marker...")
            centered = await self._center_above_marker(get_camera_frame)
            
            if not centered:
                logger.warning("Failed to center, attempting regular landing")
                self.mission_log.append({"time": time.time(), "event": "Centering failed"})
                await self.drone.land()
                return False
                
            # Phase 3: Controlled descent
            logger.info("Phase 3: Controlled descent...")
            success = await self._controlled_descent(get_camera_frame)
            
            if success:
                logger.info("✅ Precision landing completed successfully!")
                self.mission_log.append({"time": time.time(), "event": "Landing successful", "status": "SUCCESS"})
            else:
                logger.warning("Descent completed with corrections")
                self.mission_log.append({"time": time.time(), "event": "Landing completed", "status": "PARTIAL"})
                
            return success
            
        except Exception as e:
            logger.error(f"Error during precision landing: {e}")
            self.mission_log.append({"time": time.time(), "event": f"Error: {e}", "status": "ERROR"})
            await self.drone.emergency_land()
            return False
            
        finally:
            self.landing_active = False
            
    async def _search_for_marker(self, get_camera_frame, timeout=10.0):
        """Search for landing marker."""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            frame = await get_camera_frame()
            if frame is None:
                await asyncio.sleep(0.1)
                continue
                
            marker_info = self.vision.get_marker_position(frame)
            
            if marker_info and marker_info['found']:
                logger.info(f"✓ Marker found at distance: {marker_info['z']:.2f}m")
                self.mission_log.append({
                    "time": time.time(),
                    "event": "Marker detected",
                    "distance": marker_info['z']
                })
                return True
                
            await asyncio.sleep(0.1)
            
        return False
        
    async def _center_above_marker(self, get_camera_frame, max_iterations=100):
        """Center drone above marker using position control."""
        logger.info("Centering drone above marker...")
        
        # Start offboard mode for precise control
        await self.drone.start_offboard_mode()
        
        # Get initial position
        position = await self.drone.get_position()
        target_alt = position.relative_altitude_m
        
        centered_count = 0
        required_centered_frames = 10  # Stay centered for N frames
        
        for i in range(max_iterations):
            frame = await get_camera_frame()
            if frame is None:
                await asyncio.sleep(0.1)
                continue
                
            marker_info = self.vision.get_marker_position(frame)
            
            if not marker_info or not marker_info['found']:
                logger.warning("Lost marker during centering")
                centered_count = 0
                await asyncio.sleep(0.1)
                continue
                
            # Check if centered
            if self.vision.is_centered(marker_info, frame.shape):
                centered_count += 1
                logger.info(f"Centered: {centered_count}/{required_centered_frames}")
                
                if centered_count >= required_centered_frames:
                    logger.info("✓ Successfully centered!")
                    await self.drone.stop_offboard_mode()
                    return True
            else:
                centered_count = 0
                
            # Calculate correction based on marker position
            # marker_info['x'] and 'y' are in camera frame (meters)
            correction_x = -marker_info['x'] * settings.KP_HORIZONTAL
            correction_y = -marker_info['y'] * settings.KP_HORIZONTAL
            
            # Limit corrections
            correction_x = max(-settings.LATERAL_SPEED, min(settings.LATERAL_SPEED, correction_x))
            correction_y = max(-settings.LATERAL_SPEED, min(settings.LATERAL_SPEED, correction_y))
            
            # Get current position
            position = await self.drone.get_position()
            
            # Send position command (NED frame)
            # In NED: North, East, Down (negative = up)
            await self.drone.send_ned_position(
                correction_x,  # North correction
                correction_y,  # East correction
                -target_alt,   # Maintain altitude (negative because down is positive)
                0.0            # Maintain yaw
            )
            
            await asyncio.sleep(0.1)
            
        logger.warning("Max iterations reached, centering incomplete")
        await self.drone.stop_offboard_mode()
        return False
        
    async def _controlled_descent(self, get_camera_frame):
        """Perform controlled descent while tracking marker."""
        logger.info("Starting controlled descent...")
        
        # Start offboard mode
        await self.drone.start_offboard_mode()
        
        position = await self.drone.get_position()
        current_altitude = position.relative_altitude_m
        
        lost_marker_count = 0
        max_lost_frames = 30
        
        while current_altitude > settings.LANDING_THRESHOLD:
            frame = await get_camera_frame()
            if frame is None:
                await asyncio.sleep(0.1)
                continue
                
            marker_info = self.vision.get_marker_position(frame)
            
            # Update position
            position = await self.drone.get_position()
            current_altitude = position.relative_altitude_m
            
            if not marker_info or not marker_info['found']:
                lost_marker_count += 1
                logger.warning(f"Marker lost during descent ({lost_marker_count}/{max_lost_frames})")
                
                if lost_marker_count > max_lost_frames:
                    logger.error("Lost marker for too long, emergency landing")
                    await self.drone.stop_offboard_mode()
                    await self.drone.emergency_land()
                    return False
                    
                # Continue descent without corrections
                await self.drone.send_ned_position(0.0, 0.0, -current_altitude + settings.DESCENT_RATE * 0.1, 0.0)
                await asyncio.sleep(0.1)
                continue
                
            # Reset lost counter
            lost_marker_count = 0
            
            # Calculate corrections
            correction_x = -marker_info['x'] * settings.KP_HORIZONTAL * 0.5  # Gentler corrections during descent
            correction_y = -marker_info['y'] * settings.KP_HORIZONTAL * 0.5
            
            # Limit corrections
            correction_x = max(-settings.LATERAL_SPEED * 0.5, min(settings.LATERAL_SPEED * 0.5, correction_x))
            correction_y = max(-settings.LATERAL_SPEED * 0.5, min(settings.LATERAL_SPEED * 0.5, correction_y))
            
            # Calculate descent
            target_altitude = current_altitude - settings.DESCENT_RATE * 0.1
            target_altitude = max(settings.LANDING_THRESHOLD, target_altitude)
            
            # Send position command
            await self.drone.send_ned_position(
                correction_x,
                correction_y,
                -target_altitude,
                0.0
            )
            
            logger.info(f"Descending: Alt={current_altitude:.2f}m, Offset=({marker_info['x']:.2f}, {marker_info['y']:.2f})")
            
            await asyncio.sleep(0.1)
            
        # Final landing
        logger.info("Approaching ground, switching to land mode...")
        await self.drone.stop_offboard_mode()
        await self.drone.land()
        
        # Wait for landing
        async for in_air in self.drone.drone.telemetry.in_air():
            if not in_air:
                break
                
        logger.info("✓ Touchdown confirmed!")
        return True
        
    def get_mission_log(self):
        """Return mission log."""
        return self.mission_log
        
    def clear_log(self):
        """Clear mission log."""
        self.mission_log = []


async def test_landing_controller():
    """Test landing controller with simulated camera."""
    from drone_controller import DroneController
    from vision_system import VisionSystem
    import cv2
    
    # Initialize
    drone = DroneController()
    vision = VisionSystem()
    landing = LandingController(drone, vision)
    
    # Mock camera function for testing
    async def get_test_frame():
        # In real use, this would grab frame from Gazebo camera
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        return frame
    
    # Connect and prepare
    await drone.connect()
    await drone.arm()
    await drone.takeoff(10.0)
    
    # Execute landing
    success = await landing.execute_precision_landing(get_test_frame)
    
    # Print log
    print("\n=== Mission Log ===")
    for entry in landing.get_mission_log():
        print(entry)
    
    await drone.disarm()


if __name__ == "__main__":
    import numpy as np
    asyncio.run(test_landing_controller())