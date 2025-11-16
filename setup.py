from setuptools import setup, find_packages

setup(
    name="drone_docking_system",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "mavsdk==1.4.2",
        "opencv-python==4.8.1.78",
        "opencv-contrib-python==4.8.1.78",
        "flask==3.0.0",
        "numpy==1.24.3",
        "matplotlib==3.7.2",
        "requests==2.31.0",
        "aioconsole==0.7.0",
    ],
    python_requires=">=3.8",
)
