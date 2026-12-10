import os
import cv2
import urllib.request
import numpy as np

def download_sample_if_needed(video_dir: str) -> str:
    """Downloads sample CCTV pedestrian video if not available locally."""
    target_path = os.path.join(video_dir, "sample_raw_cctv.mp4")
    if os.path.exists(target_path) and os.path.getsize(target_path) > 10000:
        return target_path

    url = "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/people-detection.mp4"
    print(f"Acquiring real CCTV sample video from {url}...")
    try:
        urllib.request.urlretrieve(url, target_path)
        print(f"Sample CCTV video downloaded to {target_path}")
        return target_path
    except Exception as e:
        print(f"Download notice: {e}")
        return ""

def generate_multi_camera_videos(output_dir: str = "data/videos"):
    """
    Generates 3 multi-camera video feeds (Camera A, Camera B, Camera C)
    from CCTV footage with temporal transitions.
    """
    os.makedirs(output_dir, exist_ok=True)
    raw_sample = download_sample_if_needed(output_dir)

    cam_a_path = os.path.join(output_dir, "camera_01.mp4")
    cam_b_path = os.path.join(output_dir, "camera_02.mp4")
    cam_c_path = os.path.join(output_dir, "camera_03.mp4")

    if raw_sample and os.path.exists(raw_sample):
        cap = cv2.VideoCapture(raw_sample)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')

        frames = []
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frames.append(frame)
        cap.release()

        n = len(frames)
        print(f"Extracting multi-camera streams from {n} CCTV frames...")

        # Camera A: frames 0 to 180
        out_a = cv2.VideoWriter(cam_a_path, fourcc, fps, (width, height))
        for f in frames[:min(180, n)]:
            frame_annotated = f.copy()
            cv2.putText(frame_annotated, "CAM A (LOBBY)", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            out_a.write(frame_annotated)
        out_a.release()

        # Camera B: frames 140 to 320
        out_b = cv2.VideoWriter(cam_b_path, fourcc, fps, (width, height))
        start_b = min(140, n - 1)
        end_b = min(320, n)
        for f in frames[start_b:end_b]:
            frame_annotated = f.copy()
            cv2.putText(frame_annotated, "CAM B (HALLWAY)", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            out_b.write(frame_annotated)
        out_b.release()

        # Camera C: frames 280 to 460
        out_c = cv2.VideoWriter(cam_c_path, fourcc, fps, (width, height))
        start_c = min(280, n - 1)
        end_c = min(460, n)
        for f in frames[start_c:end_c]:
            frame_annotated = f.copy()
            cv2.putText(frame_annotated, "CAM C (EXIT)", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            out_c.write(frame_annotated)
        out_c.release()

        print("Multi-camera video feeds generated successfully:")
        print(f" - Camera A (Lobby): {cam_a_path}")
        print(f" - Camera B (Hallway): {cam_b_path}")
        print(f" - Camera C (Exit): {cam_c_path}")
        return

if __name__ == "__main__":
    generate_multi_camera_videos()
