import cv2
from ultralytics import YOLO
import planned_pick_and_place as pick
from pixel_to_robot import pixel_to_robot

MODEL_PATH = "/Users/carl/Vscode/Robotic_arms/database/runs/apple_pen_bottle/weights/best.pt"
CONFIDENCE_THRESHOLD = 0.2
ORIENTATION_ASPECT_RATIO = 1.3
VALID_OBJECTS = {"pen", "apple", "bottle"}

def ask_for_target_object():
    target = input("Target object (pen, apple, bottle): ").strip().lower()

    if target not in VALID_OBJECTS:
        valid_names = ", ".join(sorted(VALID_OBJECTS))
        raise ValueError(f"Unknown object '{target}'. Please choose one of: {valid_names}")

    return target


def classify_object_orientation(label, bbox):
    x1, y1, x2, y2 = bbox
    width = max(x2 - x1, 1)
    height = max(y2 - y1, 1)
    aspect_ratio = width / height

    if label == "apple":
        return "not_required", aspect_ratio
    if aspect_ratio >= ORIENTATION_ASPECT_RATIO:
        return "horizontal", aspect_ratio
    if aspect_ratio <= 1.0 / ORIENTATION_ASPECT_RATIO:
        return "vertical", aspect_ratio
    return "ambiguous", aspect_ratio


def get_best_matching_detection(result, model, target_object):
    best_detection = None

    for box in result.boxes:
        confidence = float(box.conf[0])
        if confidence < CONFIDENCE_THRESHOLD:
            continue

        class_id = int(box.cls[0])
        model_label = str(model.names[class_id])
        label = model_label.lower()

        if label != target_object.lower():
            continue

        x1, y1, x2, y2 = box.xyxy[0].tolist()
        center_x = int((x1 + x2) / 2)
        center_y = int((y1 + y2) / 2)

        bbox = (int(x1), int(y1), int(x2), int(y2))
        orientation, aspect_ratio = classify_object_orientation(label, bbox)

        detection = {
            "label": label,
            "confidence": confidence,
            "bbox": bbox,
            "center": (center_x, center_y),
            "orientation": orientation,
            "aspect_ratio": aspect_ratio,
        }

        if best_detection is None or confidence > best_detection["confidence"]:
            best_detection = detection

    return best_detection


def draw_detection(frame, detection):
    x1, y1, x2, y2 = detection["bbox"]
    center_x, center_y = detection["center"]
    label = detection["label"]
    confidence = detection["confidence"]
    orientation = detection["orientation"]
    aspect_ratio = detection["aspect_ratio"]
    color = (0, 0, 255) if orientation == "ambiguous" else (0, 255, 0)

    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    cv2.circle(frame, (center_x, center_y), 5, (0, 0, 255), -1)
    cv2.putText(
        frame,
        f"TARGET: {label} {confidence:.2f} ({center_x}, {center_y})",
        (x1, max(y1 - 32, 20)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        color,
        2,
    )
    cv2.putText(
        frame,
        f"POSE: {orientation.upper()} ratio={aspect_ratio:.2f}",
        (x1, max(y1 - 10, 42)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        color,
        2,
    )


def plan_robot_pose(detection):
    pixel_x, pixel_y = detection["center"]
    robot_x, robot_y = pixel_to_robot(pixel_x, pixel_y, detection["label"])

    return [
        robot_x,
        robot_y,
        pick.APPROACH_Z,
        pick.RX,
        pick.RY,
        pick.RZ,
    ]


def print_detection(detection):
    target_pose = plan_robot_pose(detection)
    x1, y1, x2, y2 = detection["bbox"]

    print(
        "Selected target: "
        f"label={detection['label']}, "
        f"confidence={detection['confidence']:.2f}, "
        f"bbox={detection['bbox']}, "
        f"center={detection['center']}, "
        f"orientation={detection['orientation']}, "
        f"aspect_ratio={detection['aspect_ratio']:.2f}"
    )
    print(
        f"OBJECT POSE: {detection['orientation'].upper()} "
        f"(box width={x2 - x1}px, height={y2 - y1}px)"
    )
    print(f"Planned robot approach pose: p{target_pose}")


def main():
    target_object = ask_for_target_object()
    model = YOLO(MODEL_PATH)

    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        raise RuntimeError("Camera could not be opened")

    print(f"Looking for: {target_object}")
    print("Press q to quit.")

    while True:
        ret, frame = camera.read()
        if not ret:
            print("Could not read frame")
            break

        results = model(frame, verbose=False)
        selected_detection = get_best_matching_detection(results[0], model, target_object)
        display_frame = results[0].plot()

        if selected_detection:
            print_detection(selected_detection)
            draw_detection(display_frame, selected_detection)
        else:
            cv2.putText(
                display_frame,
                f"No {target_object} detected above {CONFIDENCE_THRESHOLD:.2f}",
                (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2,
            )

        display_preview = cv2.resize(
            display_frame,
            None,
            fx=0.40,
            fy=0.40,
            interpolation=cv2.INTER_AREA,
        )
        cv2.imshow("Select Target Object", display_preview)

        if cv2.waitKey(1) == ord("q"):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
