"""
Main application for autonomous drone docking system.
Integrates drone control, vision, and landing controller.
"""

import asyncio
import logging
import time
import cv2
import numpy as np
from datetime import datetime
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import settings
from drone_controller import DroneController
from vision_system import VisionSystem
from landing_controller import LandingController

logging.basicConfig(
    level=settings.LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DockingSystem:
    """Main autonomous docking system."""
    
    def __init__(self):
        self.drone = DroneController()
        self.vision = VisionSystem()
        self.landing = LandingController(self.drone, self.vision)
        
        self.current_frame = None
        self.mission_status = "IDLE"
        self.mission_start_time = None
        
        # For Gazebo camera simulation
        self.use_simulated_camera = settings.USE_GAZEBO_CAMERA
        
    async def initialize(self):
        """Initialize all systems."""
        logger.info("Initializing docking system...")
        
        # Connect to drone
        await self.drone.connect()
        logger.info("✓ Drone connected")
        
        # Initialize camera (simulated for now)
        if self.use_simulated_camera:
            logger.info("✓ Using simulated camera")
        else:
            logger.info("✓ Vision system ready")
            
        logger.info("System initialization complete!")
        
    async def get_camera_frame(self):
        """
        Get current camera frame.
        In real implementation, this would grab from Gazebo camera topic.
        For now, we'll simulate it.
        """
        if self.use_simulated_camera:
            # Generate simulated frame with ArUco marker
            frame = self._generate_simulated_frame()
        else:
            # In real case, subscribe to Gazebo camera topic
            # For now, use webcam or return None
            frame = self.current_frame
            
        return frame
        
    def _generate_simulated_frame(self):
        """Generate a simulated camera frame with ArUco marker."""
        # Create blank image
        frame = np.ones((480, 640, 3), dtype=np.uint8) * 200
        
        # Generate ArUco marker
        aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        marker_image = cv2.aruco.generateImageMarker(aruco_dict, settings.MARKER_ID, 200)
        
        # Place marker in center (simulate overhead view)
        h, w = frame.shape[:2]
        marker_size = 200
        x = (w - marker_size) // 2
        y = (h - marker_size) // 2
        
        # Convert marker to color
        marker_color = cv2.cvtColor(marker_image, cv2.COLOR_GRAY2BGR)
        frame[y:y+marker_size, x:x+marker_size] = marker_color
        
        return frame
        
    async def run_full_mission(self):
        """Run complete autonomous docking mission."""
        try:
            self.mission_status = "RUNNING"
            self.mission_start_time = time.time()
            
            logger.info("=" * 50)
            logger.info("STARTING AUTONOMOUS DOCKING MISSION")
            logger.info("=" * 50)
            
            # Step 1: Arm and takeoff
            logger.info("\n[1/4] Arming and taking off...")
            await self.drone.arm()
            await self.drone.takeoff(settings.TAKEOFF_ALTITUDE)
            await asyncio.sleep(2)
            
            # Step 2: Navigate to approach position (simulate)
            logger.info("\n[2/4] Navigating to landing zone...")
            await asyncio.sleep(3)  # Simulate navigation time
            
            # Step 3: Execute precision landing
            logger.info("\n[3/4] Executing precision landing...")
            success = await self.landing.execute_precision_landing(self.get_camera_frame)
            
            if success:
                self.mission_status = "SUCCESS"
                logger.info("\n✅ MISSION COMPLETED SUCCESSFULLY!")
            else:
                self.mission_status = "FAILED"
                logger.warning("\n⚠️ MISSION COMPLETED WITH WARNINGS")
                
            # Step 4: Disarm
            logger.info("\n[4/4] Disarming...")
            await asyncio.sleep(2)
            await self.drone.disarm()
            
            # Mission summary
            elapsed_time = time.time() - self.mission_start_time
            logger.info("\n" + "=" * 50)
            logger.info(f"MISSION SUMMARY")
            logger.info(f"Status: {self.mission_status}")
            logger.info(f"Duration: {elapsed_time:.1f}s")
            logger.info("=" * 50)
            
            # Save mission log
            self._save_mission_log()
            
            return success
            
        except Exception as e:
            logger.error(f"Mission failed with error: {e}")
            self.mission_status = "ERROR"
            await self.drone.emergency_land()
            return False
            
    async def run_test_flight(self):
        """Run a simple test flight without landing."""
        logger.info("Starting test flight...")
        
        try:
            # Arm and takeoff
            await self.drone.arm()
            await self.drone.takeoff(5.0)
            
            # Hold position
            logger.info("Holding position for 10 seconds...")
            await asyncio.sleep(10)
            
            # Land
            await self.drone.land()
            await self.drone.disarm()
            
            logger.info("Test flight completed!")
            return True
            
        except Exception as e:
            logger.error(f"Test flight failed: {e}")
            return False
            
    async def test_vision_system(self):
        """Test vision system independently."""
        logger.info("Testing vision system...")
        
        for i in range(10):
            frame = await self.get_camera_frame()
            marker_info = self.vision.get_marker_position(frame)
            
            if marker_info and marker_info['found']:
                logger.info(f"✓ Marker detected: distance={marker_info['z']:.2f}m")
            else:
                logger.info("✗ Marker not detected")
                
            # Visualize
            output = self.vision.draw_detections(frame, marker_info)
            cv2.imshow('Vision Test', output)
            if cv2.waitKey(100) & 0xFF == ord('q'):
                break
                
            await asyncio.sleep(0.5)
            
        cv2.destroyAllWindows()
        logger.info("Vision test completed!")
        
    def _save_mission_log(self):
        """Save mission log to file."""
        os.makedirs(settings.LOG_DIRECTORY, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(settings.LOG_DIRECTORY, f"mission_{timestamp}.log")
        
        with open(log_file, 'w') as f:
            f.write(f"Mission Status: {self.mission_status}\n")
            f.write(f"Start Time: {datetime.fromtimestamp(self.mission_start_time)}\n")
            f.write(f"Duration: {time.time() - self.mission_start_time:.2f}s\n\n")
            f.write("Event Log:\n")
            
            for entry in self.landing.get_mission_log():
                f.write(f"{entry}\n")
                
        logger.info(f"Mission log saved to {log_file}")
        
    async def shutdown(self):
        """Shutdown system gracefully."""
        logger.info("Shutting down docking system...")
        
        if self.mission_status == "RUNNING":
            logger.warning("Emergency shutdown during active mission!")
            await self.drone.emergency_land()
            
        logger.info("Shutdown complete")


async def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Autonomous Drone Docking System')
    parser.add_argument('--mode', choices=['full', 'test', 'vision'], default='full',
                       help='Operation mode: full mission, test flight, or vision test')
    args = parser.parse_args()
    
    # Create system
    system = DockingSystem()
    
    try:
        # Initialize
        await system.initialize()
        
        # Run selected mode
        if args.mode == 'full':
            await system.run_full_mission()
        elif args.mode == 'test':
            await system.run_test_flight()
        elif args.mode == 'vision':
            await system.test_vision_system()
            
    except KeyboardInterrupt:
        logger.info("\nReceived interrupt signal")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        await system.shutdown()


if __name__ == "__main__":
    asyncio.run(main())