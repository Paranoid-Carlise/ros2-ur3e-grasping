from collections import defaultdict, deque

import cv2
from ultralytics import YOLO

MODEL_PATH = "/Users/carl/Vscode/Robotic_arms/database/runs/detect/train-2/weights/best.pt"
CONFIDENCE_THRESHOLD = 0.5
USE_STABLE_CENTER = True
STABLE_FRAME_COUNT = 5
STABLE_PIXEL_TOLERANCE = 20

model = YOLO(MODEL_PATH)
center_history = defaultdict(lambda: deque(maxlen=STABLE_FRAME_COUNT))


def get_stable_center(label):
    points = center_history[label]
    if len(points) < STABLE_FRAME_COUNT:
        return None

    xs = [point[0] for point in points]
    ys = [point[1] for point in points]

    if max(xs) - min(xs) > STABLE_PIXEL_TOLERANCE:
        return None
    if max(ys) - min(ys) > STABLE_PIXEL_TOLERANCE:
        return None

    stable_x = int(sum(xs) / len(xs))
    stable_y = int(sum(ys) / len(ys))
    return stable_x, stable_y

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    raise RuntimeError("Camera could not be opened")

while True:
    ret, frame = camera.read()
    if not ret:
        print("Could not read frame")
        break

    results = model(frame, verbose=False)

    for result in results:
        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            confidence = float(box.conf[0])
            if confidence < CONFIDENCE_THRESHOLD:
                continue

            class_id = int(box.cls[0])
            label = model.names[class_id]

            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)
            center_history[label].append((center_x, center_y))
            stable_center = get_stable_center(label) if USE_STABLE_CENTER else None

            print(f"{label}: center=({center_x}, {center_y}), confidence={confidence:.2f}")
            if stable_center:
                print(f"{label}: stable_center={stable_center}")

            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            cv2.circle(frame, (center_x, center_y), 5, (0, 0, 255), -1)
            cv2.putText(
                frame,
                f"{label} {confidence:.2f} ({center_x}, {center_y})",
                (int(x1), int(y1) - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
            )
            if stable_center:
                stable_x, stable_y = stable_center
                cv2.circle(frame, (stable_x, stable_y), 8, (255, 0, 0), -1)
                cv2.putText(
                    frame,
                    f"stable ({stable_x}, {stable_y})",
                    (stable_x + 10, stable_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 0, 0),
                    2,
                )

    cv2.imshow("YOLO Camera Test", frame)

    if cv2.waitKey(1) == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
