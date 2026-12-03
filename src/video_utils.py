from pathlib import Path
import cv2

def extract_video_frames(video_path, every_n_seconds=2, max_frames=60):
    """Extract sampled frames from a video file using OpenCV."""
    path = Path(video_path)
    if not path.exists():
        raise FileNotFoundError(video_path)
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError("Could not open video file")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    interval = max(1, int(fps * every_n_seconds))
    frames = []
    index = 0
    while len(frames) < max_frames:
        ok, image = cap.read()
        if not ok:
            break
        if index % interval == 0:
            frames.append({"frame_number": index, "image": image,
                           "timestamp_seconds": index / fps})
        index += 1
    cap.release()
    return frames
