"""Experimental, CPU-only portrait reframing for stable one/two-person shots.

Face boxes are anonymous geometry, not identities. Mouth movement plus audio
energy is only a heuristic; uncertain or changing scenes keep the whole frame.
"""
import math
import subprocess
import threading

import numpy as np

WIDTH, HEIGHT, FPS = 360, 202, 4
MAX_SECONDS = 180
_gate = threading.Lock()


def _run(args):
    result = subprocess.run(args, capture_output=True, timeout=90,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        return b""
    return result.stdout


def stable_faces(detections):
    """Require consistent face counts and positions across at least 80% of probes."""
    if len(detections) < 3:
        return []
    counts = [len(row) for row in detections]
    count = max((1, 2), key=counts.count)
    if counts.count(count) / len(counts) < .8 or any(n > 2 for n in counts):
        return []
    boxes = np.asarray([sorted(row, key=lambda b: b[0]) for row in detections
                        if len(row) == count], dtype=float)
    centres = boxes[:, :, :2] + boxes[:, :, 2:] / 2
    if np.any(np.ptp(centres, axis=0) > np.array([WIDTH * .10, HEIGHT * .12])):
        return []
    median = np.median(boxes, axis=0).astype(int)
    if count == 2 and (median[1, 0] - median[0, 0]) < WIDTH * .20:
        return []
    return [tuple(int(v) for v in row) for row in median]


def mouth_activity(frames, box):
    x, y, w, h = box
    x0, x1 = max(0, x + w // 5), min(WIDTH, x + 4 * w // 5)
    y0, y1 = max(0, y + h // 2), min(HEIGHT, y + 9 * h // 10)
    if x1 <= x0 or y1 <= y0:
        return np.zeros(len(frames) - 1)
    patch = frames[:, y0:y1, x0:x1].astype(np.int16)
    return np.abs(np.diff(patch, axis=0)).mean(axis=(1, 2))


def speaker_windows(activity, audio):
    """One vote per second, only when audio is present and motion is distinguishable."""
    if not len(audio) or not np.any(audio):
        return []
    votes = []
    for i in range(min(len(audio), len(activity) // FPS)):
        a, b = activity[i * FPS:(i + 1) * FPS].mean(axis=0)
        total = a + b
        if audio[i] < .18 or total < 1.5 or abs(a - b) / total < .25:
            votes.append(None)
        else:
            votes.append(0 if a > b else 1)
    return votes


def plan_for_votes(votes, centres):
    """Switch only after two consecutive confident seconds; limit hard cuts."""
    confident = [v for v in votes if v in (0, 1)]
    if len(confident) < max(2, len(votes) * .5):
        return []
    # Don't crop one participant out before a confident speaker is established.
    initial = next((v for v in votes[:2] if v is not None), None)
    if initial is None:
        return []
    current, pending, streak = initial, None, 0
    plan = [(0, centres[current])]
    for second, vote in enumerate(votes):
        if vote is None or vote == current:
            pending, streak = None, 0
            continue
        if vote != pending:
            pending, streak = vote, 1
        else:
            streak += 1
        if streak >= 2:
            current = vote
            plan.append((second, centres[current]))
            pending, streak = None, 0
            if len(plan) > 20:
                return []
    return plan


def analyze(src, start, end):
    """Return [(relative seconds, normalized horizontal centre)] or [] for safe fill."""
    duration = end - start
    if not math.isfinite(duration) or not 1 <= duration <= MAX_SECONDS:
        return []
    if not _gate.acquire(blocking=False):
        return []
    try:
        import cv2
        # The optional OpenCV wheel ships the frontal face cascade.
        detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if detector.empty():
            return []
        common = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{duration:.3f}", "-i", str(src)]
        raw = _run(common + ["-an", "-vf", f"fps={FPS},scale={WIDTH}:{HEIGHT},format=gray",
                             "-frames:v", str(math.ceil(duration * FPS)), "-f", "rawvideo", "-"])
        size = WIDTH * HEIGHT
        n = len(raw) // size
        if n < FPS * 2:
            return []
        frames = np.frombuffer(raw[:n * size], np.uint8).reshape(n, HEIGHT, WIDTH)
        detections = [detector.detectMultiScale(frame, scaleFactor=1.15, minNeighbors=5, minSize=(32, 32))
                      for frame in frames[::FPS]]
        faces = stable_faces(detections)
        if not faces:
            return []
        centres = [(x + w / 2) / WIDTH for x, y, w, h in faces]
        if len(faces) == 1:
            return [(0, centres[0])]
        raw_audio = _run(common + ["-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"])
        if len(raw_audio) < 16000:
            return []
        samples = np.frombuffer(raw_audio[:len(raw_audio) // 16000 * 16000], dtype="<i2").astype(np.float32)
        audio = np.sqrt(np.mean(samples.reshape(-1, 8000) ** 2, axis=1))
        peak = float(audio.max())
        if peak < 100:
            return []
        activity = np.column_stack([mouth_activity(frames, box) for box in faces])
        return plan_for_votes(speaker_windows(activity, audio / peak), centres)
    except Exception:
        # Optional analysis must never prevent an ordinary render.
        return []
    finally:
        _gate.release()


def crop_expression(plan):
    """Numeric-only FFmpeg x expression. Crop is clamped to valid image bounds."""
    if not plan or len(plan) > 20:
        raise ValueError("Invalid crop plan")
    previous = -1
    for t, x in plan:
        if not math.isfinite(t) or not math.isfinite(x) or t <= previous or not 0 <= x <= 1:
            raise ValueError("Invalid crop keyframe")
        previous = t
    if plan[0][0] != 0:
        raise ValueError("Crop plan must start at zero")
    expr = f"{plan[-1][1]:.5f}"
    for i in range(len(plan) - 2, -1, -1):
        expr = f"if(lt(t,{plan[i+1][0]:.3f}),{plan[i][1]:.5f},{expr})"
    return f"max(0,min(iw-ow,iw*({expr})-ow/2))"
