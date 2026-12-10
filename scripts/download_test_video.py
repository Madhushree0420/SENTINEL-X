import os
import urllib.request
import cv2
import numpy as np

def main():
    video_dir = os.path.join("data", "videos")
    os.makedirs(video_dir, exist_ok=True)
    target_path = os.path.join(video_dir, "camera_01.mp4")

    # URL to a reliable small public sample video of people walking
    url = "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/people-detection.mp4"
    
    print(f"Attempting to download sample video from {url}...")
    try:
        urllib.request.urlretrieve(url, target_path)
        print(f"Download successful! Saved to {target_path}")
        return
    except Exception as e:
        print(f"Download failed: {e}")
        print("Falling back to generating a synthetic video with moving pedestrians...")
        generate_synthetic_video(target_path)

def generate_synthetic_video(output_path):
    # Create a synthetic video of size 640x480, 24fps, 5 seconds
    width, height = 640, 480
    fps = 24
    duration_sec = 5
    num_frames = fps * duration_sec
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # Initialize some "pedestrians" moving across the screen
    # Each pedestrian is a dict: {pos: [x, y], speed: [vx, vy], color: (b, g, r), size: (w, h)}
    pedestrians = [
        {"pos": [50, 250], "speed": [3, 0], "color": (100, 100, 255), "size": (40, 100)},
        {"pos": [580, 300], "speed": [-2, 0], "color": (100, 255, 100), "size": (45, 110)},
        {"pos": [300, 100], "speed": [1, 2], "color": (255, 100, 100), "size": (35, 90)}
    ]
    
    for f in range(num_frames):
        # Draw a simple surveillance background (gray floor, white walls)
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:] = (50, 50, 50)  # Dark background
        
        # Draw some background static lines to simulate corridors
        cv2.line(frame, (0, 150), (width, 150), (120, 120, 120), 2)
        cv2.line(frame, (0, 350), (width, 350), (120, 120, 120), 2)
        
        # Draw and move pedestrians
        for ped in pedestrians:
            x, y = ped["pos"]
            w, h = ped["size"]
            
            # Draw a representation of a person: head (circle) and body (rectangle)
            # Head
            cv2.circle(frame, (x + w//2, y), w//3, ped["color"], -1)
            # Body
            cv2.rectangle(frame, (x, y + w//3), (x + w, y + h), ped["color"], -1)
            # Face / features to look more realistic
            cv2.circle(frame, (x + w//2, y - 2), 2, (255, 255, 255), -1)
            
            # Update position
            ped["pos"][0] += ped["speed"][0]
            ped["pos"][1] += ped["speed"][1]
            
            # Wrap around boundaries
            if ped["pos"][0] > width + 50:
                ped["pos"][0] = -w
            elif ped["pos"][0] < -w - 50:
                ped["pos"][0] = width
            if ped["pos"][1] > height + 50:
                ped["pos"][1] = -h
            elif ped["pos"][1] < -h - 50:
                ped["pos"][1] = height
                
        out.write(frame)
        
    out.release()
    print(f"Synthetic video generated successfully! Saved to {output_path}")

if __name__ == "__main__":
    main()
