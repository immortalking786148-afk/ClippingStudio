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
    sizes = boxes[:, :, 2:]
    if np.any(np.ptp(sizes, axis=0) > np.maximum(8, np.median(sizes, axis=0) * .35)):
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


def scene_change(frames, threshold=32.0):
    """Conservative cut/large-motion gate, not a complete scene detector."""
    for before, after in zip(frames[:-1], frames[1:]):
        delta = np.abs(before[::4, ::4].astype(np.int16) - after[::4, ::4])
        if float(delta.mean()) >= threshold:
            return True
    return False


def conversation(votes):
    """Both faces must have meaningful audio-gated activity."""
    valid = [v for v in votes if v in (0, 1)]
    return (len(valid) >= max(4, len(votes) * .5)
            and min(valid.count(0), valid.count(1)) / len(valid) >= .20)


def split_regions(faces, aspect, panel_aspect=1080 / 960):
    """Normalized source rectangles; reject if both faces cannot be framed separately."""
    if len(faces) != 2 or not math.isfinite(aspect) or aspect <= 1:
        return []
    normalized = [(x / WIDTH, y / HEIGHT, w / WIDTH, h / HEIGHT)
                  for x, y, w, h in sorted(faces)]
    result = []
    for i, (x, y, w, h) in enumerate(normalized):
        # Keep some torso and headroom, but avoid placing both faces in a panel.
        cx, cy = x + w / 2, y + h * .85
        crop_h = max(.52, h * 2.2, w * 1.6 * aspect / panel_aspect)
        crop_w = crop_h * panel_aspect / aspect
        if crop_w > 1 or crop_h > 1:
            return []
        left = min(max(cx - crop_w / 2, 0), 1 - crop_w)
        top = min(max(cy - crop_h / 2, 0), 1 - crop_h)
        other = normalized[1 - i]
        other_cx = other[0] + other[2] / 2
        if not (left <= x and x + w <= left + crop_w and top <= y and y + h <= top + crop_h):
            return []
        if left <= other_cx <= left + crop_w:
            return []
        result.append((left, top, crop_w, crop_h))
    return result


def tracking_plan(detections):
    """Conservative horizontal tracking for one face in a continuous shot."""
    if len(detections) < 3 or any(len(row) != 1 for row in detections):
        return []
    boxes = np.asarray([row[0] for row in detections], dtype=float)
    if not np.all(np.isfinite(boxes)) or np.any(boxes[:, 2:] <= 0):
        return []
    centres = (boxes[:, 0] + boxes[:, 2] / 2) / WIDTH
    vertical = (boxes[:, 1] + boxes[:, 3] / 2) / HEIGHT
    if np.any((centres < 0) | (centres > 1)) or np.ptp(vertical) > .18:
        return []
    if np.any(np.abs(np.diff(centres)) > .15):
        return []
    sizes = boxes[:, 2:]
    if np.any(np.ptp(sizes, axis=0) > np.maximum(8, np.median(sizes, axis=0) * .35)):
        return []
    if np.ptp(centres) < .05:
        return [(0, float(np.median(centres)))]
    # Smooth isolated jitter and cap expression complexity.
    smooth = np.array([np.median(centres[max(0, i-1):i+2]) for i in range(len(centres))])
    indices = np.unique(np.linspace(0, len(smooth)-1, min(20, len(smooth))).astype(int))
    if np.max(np.abs(np.interp(np.arange(len(smooth)), indices, smooth) - centres)) > .08:
        return []
    return [(int(i), float(smooth[i])) for i in indices]


def analyze(src, start, end):
    """Backward compatible speaker-only interface."""
    layout, plan = analyze_layout(src, start, end)
    return plan if layout == "speaker" else []


def analyze_layout(src, start, end, aspect=16 / 9, smart=False):
    """Return (layout, normalized crop plan); blur is the safe fallback."""
    duration = end - start
    if not math.isfinite(duration) or not 1 <= duration <= MAX_SECONDS:
        return "blur", []
    if not _gate.acquire(blocking=False):
        return "blur", []
    try:
        import cv2
        # The optional OpenCV wheel ships the frontal face cascade.
        detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if detector.empty():
            return "blur", []
        common = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{duration:.3f}", "-i", str(src)]
        raw = _run(common + ["-an", "-vf", f"fps={FPS},scale={WIDTH}:{HEIGHT},format=gray",
                             "-frames:v", str(math.ceil(duration * FPS)), "-f", "rawvideo", "-"])
        size = WIDTH * HEIGHT
        n = len(raw) // size
        if n < FPS * 2:
            return "blur", []
        frames = np.frombuffer(raw[:n * size], np.uint8).reshape(n, HEIGHT, WIDTH)
        if scene_change(frames):
            return "blur", []
        detections = [detector.detectMultiScale(frame, scaleFactor=1.15, minNeighbors=5, minSize=(32, 32))
                      for frame in frames[::FPS]]
        faces = stable_faces(detections)
        if not faces:
            if smart:
                tracked = tracking_plan(detections)
                if tracked:
                    return "track", tracked
            return "blur", []
        centres = [(x + w / 2) / WIDTH for x, y, w, h in faces]
        if len(faces) == 1:
            return "speaker", [(0, centres[0])]
        raw_audio = _run(common + ["-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"])
        if len(raw_audio) < 16000:
            return "blur", []
        samples = np.frombuffer(raw_audio[:len(raw_audio) // 16000 * 16000], dtype="<i2").astype(np.float32)
        audio = np.sqrt(np.mean(samples.reshape(-1, 8000) ** 2, axis=1))
        peak = float(audio.max())
        if peak < 100:
            return "blur", []
        activity = np.column_stack([mouth_activity(frames, box) for box in faces])
        votes = speaker_windows(activity, audio / peak)
        if smart and conversation(votes):
            regions = split_regions(faces, aspect)
            if regions:
                return "split", regions
            return "blur", []
        plan = plan_for_votes(votes, centres)
        return ("speaker", plan) if plan else ("blur", [])
    except Exception:
        # Optional analysis must never prevent an ordinary render.
        return "blur", []
    finally:
        _gate.release()


def crop_expression(plan, smooth=False):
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
        t0, x0 = plan[i]
        t1, x1 = plan[i + 1]
        segment = f"{x0:.5f}"
        if smooth:
            segment = f"({x0:.5f}+({x1-x0:.5f})*max(0,min(1,(t-{t0:.3f})/{t1-t0:.3f})))"
        expr = f"if(lt(t,{t1:.3f}),{segment},{expr})"
    return f"max(0,min(iw-ow,iw*({expr})-ow/2))"



def split_filter(regions, width, height, fps):
    """Two numeric-only, bounded source crops stacked into a portrait frame."""
    if len(regions) != 2 or height % 4 or width % 2:
        raise ValueError("Invalid split geometry")
    filters = []
    for i, (x, y, w, h) in enumerate(regions):
        if (not all(math.isfinite(v) for v in (x, y, w, h))
                or min(x, y) < 0 or min(w, h) <= 0
                or x + w > 1.000001 or y + h > 1.000001):
            raise ValueError("Invalid split region")
        filters.append(
            f"[p{i}]crop=w='max(2,trunc(iw*{w:.8f}/2)*2)':h='max(2,trunc(ih*{h:.8f}/2)*2)':"
            f"x='min(iw-ow,trunc(iw*{x:.8f}/2)*2)':y='min(ih-oh,trunc(ih*{y:.8f}/2)*2)',"
            f"scale={width}:{height // 2},setsar=1[q{i}];"
        )
    return f"[0:v]fps={fps},setpts=PTS-STARTPTS,split=2[p0][p1];" + "".join(filters) + "[q0][q1]vstack=inputs=2[v0];"
