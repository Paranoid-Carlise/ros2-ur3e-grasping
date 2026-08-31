import cv2
from ultralytics import YOLO

MODEL_PATH = "/Users/carl/Vscode/Robotic_arms/database/runs/detect/train-2/weights/best.pt"

model = YOLO(MODEL_PATH)

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Could not open camera")
    exit()

print("Camera opened. Press q to quit.")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Could not read frame")
        break

    results = model(frame)

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            confidence = float(box.conf[0])
            class_name = model.names[class_id]

            x1, y1, x2, y2 = box.xyxy[0]

            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            print(
                f"Detected: {class_name}, confidence: {confidence:.2f}, "
                f"center: ({center_x}, {center_y})"
            )

    annotated_frame = results[0].plot()
    cv2.imshow("New YOLO Model Test", annotated_frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()