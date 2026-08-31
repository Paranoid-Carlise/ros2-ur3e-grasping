from pathlib import Path

from docx import Document
from docx.shared import Pt


SOURCE = Path("/Users/carl/Documents/individual project/Final project - revised introduction.docx")
OUTPUT = Path("/Users/carl/Documents/individual project/Final project - concise introduction.docx")

document = Document(SOURCE)


def find_paragraph(text):
    return next(paragraph for paragraph in document.paragraphs if paragraph.text.strip() == text)


introduction = find_paragraph("Introduction")
scope_heading = find_paragraph("1.1 Project Scope and Limitations")
aim_heading = find_paragraph("1.2 Project Aim")

# Remove the previous detailed introduction while retaining its heading.
intro_index = next(i for i, p in enumerate(document.paragraphs) if p.text.strip() == "Introduction")
scope_index = next(i for i, p in enumerate(document.paragraphs) if p.text.strip() == "1.1 Project Scope and Limitations")
for paragraph in list(document.paragraphs[intro_index + 1:scope_index]):
    paragraph._element.getparent().remove(paragraph._element)

# Replace the two-paragraph limitations discussion with a concise scope statement.
scope_index = next(i for i, p in enumerate(document.paragraphs) if p.text.strip() == "1.1 Project Scope and Limitations")
aim_index = next(i for i, p in enumerate(document.paragraphs) if p.text.strip() == "1.2 Project Aim")
for paragraph in list(document.paragraphs[scope_index + 1:aim_index]):
    paragraph._element.getparent().remove(paragraph._element)


def insert_before(anchor, text, *, space_after=6):
    paragraph = document.add_paragraph(style="Normal")
    paragraph.add_run(text)
    paragraph.paragraph_format.space_after = Pt(space_after)
    anchor._element.addprevious(paragraph._element)
    return paragraph


introductory_paragraphs = [
    (
        "Artificial intelligence (AI) is playing an increasingly important role in modern "
        "manufacturing by enabling machines to perceive their operating environments, analyse "
        "production information, and support automated decision-making. Traditional manufacturing "
        "systems commonly rely on manual inspection, fixed automation, and predefined object "
        "positions. Although these approaches can operate effectively under stable conditions, they "
        "may be affected by human fatigue, subjective judgement, and limited adaptability to product "
        "variation. Computer-vision-based automation changes this conventional approach by enabling "
        "machines to acquire and interpret visual information automatically. It can therefore improve "
        "inspection speed, repeatability, product traceability, manufacturing flexibility, and "
        "workplace safety while reducing dependence on repetitive manual operations [1], [2]."
    ),
    (
        "Computer vision is a branch of AI concerned with extracting and interpreting meaningful "
        "information from digital images and video streams [3]. Its industrial applications include "
        "quality inspection, product classification, component measurement, safety monitoring, and "
        "robotic manipulation. Object detection is particularly relevant to robotic systems because "
        "it identifies both the class and image location of an object. This allows a robot to respond "
        "to variations in object placement rather than relying entirely on fixed coordinates. The You "
        "Only Look Once (YOLO) family of single-stage detectors is widely used for real-time object "
        "detection because it provides a practical balance between detection speed and accuracy [5]."
    ),
    (
        "Despite these advantages, an object detector alone cannot perform a robotic manipulation "
        "task. Visual detections are expressed in image coordinates, whereas a robot operates within "
        "a physical coordinate system. The vision and robot systems must therefore be calibrated and "
        "integrated so that detected object locations can be converted into valid robot targets [8]. "
        "Reliable manipulation also requires appropriate grasping behaviour, motion control, "
        "communication, and operational safeguards. These requirements create a broader engineering "
        "problem that extends beyond object recognition alone."
    ),
    (
        "This project investigates the development of a real-time vision-guided pick-and-place system "
        "using a UR3e collaborative robot equipped with an OnRobot RG2 gripper. A custom YOLO11 model "
        "is used to identify three target object classes—apple, bottle, and pen—from images captured "
        "by an RGB camera. The selected object's image location is related to the robot workspace so "
        "that the robot can approach, grasp, and relocate it under controlled laboratory conditions. "
        "The work brings together computer vision, camera-to-robot calibration, robotic control, and "
        "gripper operation. The theoretical principles and detailed system architecture are presented "
        "in the following chapters."
    ),
]

for text in introductory_paragraphs:
    insert_before(scope_heading, text)

insert_before(
    aim_heading,
    "The project is limited to a fixed monocular RGB camera, a predefined tabletop workspace, and "
    "three trained object classes. Its localisation method assumes an approximately planar working "
    "surface, and performance may be affected by illumination changes, occlusion, and differences "
    "between a detected object's centre and its preferred grasp point. The system uses predefined "
    "grasp parameters and transfer routes and does not currently include depth sensing, dynamic "
    "obstacle avoidance, or autonomous collision-free motion planning.",
)

document.save(OUTPUT)
print(OUTPUT)
