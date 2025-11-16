"""
Drone controller using MAVSDK for PX4 communication.
"""

import asyncio
import logging
from mavsdk import System
from mavsdk.offboard import OffboardError, PositionNedYaw
from config import settings
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)


class DroneController:
    """High-level drone control interface."""
    
    def __init__(self):
        self.drone = System()
        self.is_connected = False
        self.home_position = None
        
    async def connect(self, connection_url=None):
        """Connect to the drone."""
        url = connection_url or settings.PX4_CONNECTION_URL
        logger.info(f"Connecting to drone at {url}")
        
        await self.drone.connect(system_address=url)
        
        logger.info("Waiting for drone to connect...")
        async for state in self.drone.core.connection_state():
            if state.is_connected:
                logger.info("Drone connected!")
                self.is_connected = True
                break
                
        # Wait for drone to have a global position estimate
        logger.info("Waiting for global position estimate...")
        async for health in self.drone.telemetry.health():
            if health.is_global_position_ok and health.is_home_position_ok:
                logger.info("Global position estimate OK")
                break
                
        # Store home position
        async for position in self.drone.telemetry.position():
            self.home_position = position
            logger.info(f"Home position: {position}")
            break
            
    async def arm(self):
        """Arm the drone."""
        logger.info("Arming drone...")
        await self.drone.action.arm()
        logger.info("Drone armed")
        
    async def disarm(self):
        """Disarm the drone."""
        logger.info("Disarming drone...")
        await self.drone.action.disarm()
        logger.info("Drone disarmed")
        
    async def takeoff(self, altitude=None):
        """Takeoff to specified altitude."""
        alt = altitude or settings.TAKEOFF_ALTITUDE
        logger.info(f"Taking off to {alt}m...")
        await self.drone.action.set_takeoff_altitude(alt)
        await self.drone.action.takeoff()
        
        # Wait until altitude is reached
        await asyncio.sleep(1)
        async for position in self.drone.telemetry.position():
            if position.relative_altitude_m > alt * 0.95:
                logger.info(f"Reached target altitude: {position.relative_altitude_m:.2f}m")
                break
            await asyncio.sleep(0.1)
            
    async def land(self):
        """Land the drone."""
        logger.info("Landing...")
        await self.drone.action.land()
        
        # Wait until landed
        async for in_air in self.drone.telemetry.in_air():
            if not in_air:
                logger.info("Landed!")
                break
                
    async def goto_location(self, lat, lon, alt):
        """Go to GPS location."""
        logger.info(f"Going to location: lat={lat}, lon={lon}, alt={alt}")
        await self.drone.action.goto_location(lat, lon, alt, 0)
        
    async def get_position(self):
        """Get current position."""
        async for position in self.drone.telemetry.position():
            return position
            
    async def get_attitude(self):
        """Get current attitude (roll, pitch, yaw)."""
        async for attitude in self.drone.telemetry.attitude_euler():
            return attitude
            
    async def start_offboard_mode(self):
        """Start offboard control mode."""
        logger.info("Starting offboard mode...")
        
        # Send initial setpoint
        await self.drone.offboard.set_position_ned(
            PositionNedYaw(0.0, 0.0, 0.0, 0.0)
        )
        
        try:
            await self.drone.offboard.start()
            logger.info("Offboard mode started")
        except OffboardError as e:
            logger.error(f"Failed to start offboard mode: {e}")
            raise
            
    async def stop_offboard_mode(self):
        """Stop offboard control mode."""
        logger.info("Stopping offboard mode...")
        await self.drone.offboard.stop()
        
    async def send_ned_velocity(self, vn, ve, vd, yaw_deg):
        """
        Send velocity command in NED frame.
        vn: velocity north (m/s)
        ve: velocity east (m/s)
        vd: velocity down (m/s)
        yaw_deg: yaw angle (degrees)
        """
        await self.drone.offboard.set_velocity_ned(
            VelocityNedYaw(vn, ve, vd, yaw_deg)
        )
        
    async def send_ned_position(self, north, east, down, yaw_deg):
        """
        Send position command in NED frame relative to home.
        north: meters north of home
        east: meters east of home
        down: meters down (negative = up)
        yaw_deg: yaw angle (degrees)
        """
        await self.drone.offboard.set_position_ned(
            PositionNedYaw(north, east, down, yaw_deg)
        )
        
    async def hold_position(self):
        """Hold current position."""
        logger.info("Holding position...")
        await self.drone.action.hold()
        
    async def return_to_launch(self):
        """Return to launch position."""
        logger.info("Returning to launch...")
        await self.drone.action.return_to_launch()
        
    async def emergency_land(self):
        """Emergency landing."""
        logger.warning("EMERGENCY LANDING!")
        await self.drone.action.land()
        
    def get_telemetry_stream(self):
        """Return telemetry streams for monitoring."""
        return {
            'position': self.drone.telemetry.position(),
            'attitude': self.drone.telemetry.attitude_euler(),
            'battery': self.drone.telemetry.battery(),
            'flight_mode': self.drone.telemetry.flight_mode(),
            'armed': self.drone.telemetry.armed(),
        }


async def test_drone_controller():
    """Test the drone controller."""
    controller = DroneController()
    
    # Connect
    await controller.connect()
    
    # Arm and takeoff
    await controller.arm()
    await controller.takeoff(5.0)
    
    # Hold for 5 seconds
    await asyncio.sleep(5)
    
    # Land
    await controller.land()
    await controller.disarm()
    

if __name__ == "__main__":
    asyncio.run(test_drone_controller())