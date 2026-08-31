from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


SOURCE = Path("/Users/carl/Documents/Final project.docx")
OUTPUT = Path("/Users/carl/Documents/individual project/Final project - revised introduction.docx")


document = Document(SOURCE)


def create_bullet_numbering(doc):
    numbering = doc.part.numbering_part.element
    abstract_ids = [
        int(element.get(qn("w:abstractNumId")))
        for element in numbering.findall(qn("w:abstractNum"))
    ]
    num_ids = [
        int(element.get(qn("w:numId")))
        for element in numbering.findall(qn("w:num"))
    ]
    abstract_id = max(abstract_ids, default=-1) + 1
    num_id = max(num_ids, default=0) + 1

    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), str(abstract_id))
    multi = OxmlElement("w:multiLevelType")
    multi.set(qn("w:val"), "singleLevel")
    abstract.append(multi)
    level = OxmlElement("w:lvl")
    level.set(qn("w:ilvl"), "0")
    start = OxmlElement("w:start")
    start.set(qn("w:val"), "1")
    level.append(start)
    num_fmt = OxmlElement("w:numFmt")
    num_fmt.set(qn("w:val"), "bullet")
    level.append(num_fmt)
    level_text = OxmlElement("w:lvlText")
    level_text.set(qn("w:val"), "•")
    level.append(level_text)
    level_jc = OxmlElement("w:lvlJc")
    level_jc.set(qn("w:val"), "left")
    level.append(level_jc)
    p_pr = OxmlElement("w:pPr")
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "num")
    tab.set(qn("w:pos"), "720")
    tabs.append(tab)
    p_pr.append(tabs)
    indent = OxmlElement("w:ind")
    indent.set(qn("w:left"), "720")
    indent.set(qn("w:hanging"), "360")
    p_pr.append(indent)
    level.append(p_pr)
    abstract.append(level)
    numbering.append(abstract)

    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(num_id))
    abstract_ref = OxmlElement("w:abstractNumId")
    abstract_ref.set(qn("w:val"), str(abstract_id))
    num.append(abstract_ref)
    numbering.append(num)
    return num_id


BULLET_NUM_ID = create_bullet_numbering(document)

# Locate the existing Introduction and Reference markers. The paragraphs between
# these markers are replaced, while the rest of the report remains unchanged.
intro_index = next(
    i for i, paragraph in enumerate(document.paragraphs)
    if paragraph.text.strip() == "Introduction"
)
reference_index = next(
    i for i, paragraph in enumerate(document.paragraphs)
    if i > intro_index and paragraph.text.strip() == "Reference"
)

intro_marker = document.paragraphs[intro_index]
reference_marker = document.paragraphs[reference_index]

for paragraph in list(document.paragraphs[intro_index + 1:reference_index]):
    paragraph._element.getparent().remove(paragraph._element)


def insert_paragraph(text="", *, bold=False, italic=False, centered=False,
                     style="Normal", space_after=6, keep_with_next=False,
                     bullet=False):
    paragraph = document.add_paragraph(style=style)
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.keep_with_next = keep_with_next
    if bullet:
        num_pr = OxmlElement("w:numPr")
        ilvl = OxmlElement("w:ilvl")
        ilvl.set(qn("w:val"), "0")
        num_id = OxmlElement("w:numId")
        num_id.set(qn("w:val"), str(BULLET_NUM_ID))
        num_pr.extend((ilvl, num_id))
        paragraph._p.get_or_add_pPr().append(num_pr)
    if centered:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    reference_marker._element.addprevious(paragraph._element)
    return paragraph


body_paragraphs = [
    (
        "Artificial intelligence (AI) is playing an increasingly important role in modern "
        "manufacturing by enabling machines to perceive their operating environments, analyse "
        "production data, and support automated decision-making. Traditional manufacturing "
        "systems commonly rely on manual inspection, fixed automation, and predefined object "
        "positions. Although these methods can operate effectively under stable production "
        "conditions, they may be affected by human fatigue, subjective judgement, and limited "
        "adaptability to variations in products or production requirements. Computer-vision-based "
        "automation changes this conventional approach by enabling machines to acquire and "
        "interpret visual information automatically in real time. Consequently, computer vision "
        "can improve inspection speed, operational repeatability, product traceability, "
        "manufacturing flexibility, and workplace safety while reducing dependence on repetitive "
        "manual operations [1], [2]."
    ),
    (
        "Computer vision is a branch of AI concerned with extracting, analysing, and interpreting "
        "meaningful information from digital images and video streams [3]. It enables machines to "
        "recognise objects, inspect product characteristics, estimate spatial information, and make "
        "decisions based on visual observations. In industrial environments, computer vision has "
        "been applied to automated quality inspection, product classification, component "
        "measurement, safety monitoring, autonomous navigation, and robotic manipulation. However, "
        "the reliability of a vision system depends on several factors, including camera position, "
        "illumination, image quality, calibration accuracy, and the relationship between the camera "
        "coordinate system and the physical workspace [4]."
    ),
    (
        "Object detection is a fundamental component of many computer-vision applications. Unlike "
        "image classification, which assigns a category to an entire image, object detection "
        "determines both the class and spatial location of individual objects. Each detection is "
        "normally represented by a predicted class label, a confidence score, and a bounding box. "
        "A bounding box defined by (x₁, y₁) and (x₂, y₂) represents the top-left and bottom-right "
        "corners of the detected object, respectively. Its centre is calculated as follows:"
    ),
]

for text in body_paragraphs:
    insert_paragraph(text)

insert_paragraph("u_c = (x₁ + x₂)/2,     v_c = (y₁ + y₂)/2", italic=True, centered=True)

more_paragraphs = [
    (
        "where u_c and v_c are the horizontal and vertical image coordinates of the detected "
        "object centre. Real-time object detection is particularly valuable in robotic "
        "manipulation because it enables a robot to respond to objects placed at varying positions "
        "instead of depending entirely on fixed and predefined coordinates [5], [6]."
    ),
    (
        "Modern object-detection methods are generally divided into two-stage and single-stage "
        "approaches. Two-stage detectors first generate candidate object regions and then classify "
        "those regions, whereas single-stage detectors perform localisation and classification "
        "within a unified inference process. Single-stage approaches are generally well suited to "
        "real-time engineering applications because of their comparatively fast inference speed. "
        "The You Only Look Once (YOLO) family is a widely adopted example of single-stage object "
        "detection [5]. In this project, a lightweight YOLO11n model is trained to detect three "
        "target object classes: apple, bottle, and pen. The model is selected to provide an "
        "appropriate balance between detection accuracy, inference speed, and the available "
        "computational resources."
    ),
    (
        "Object detection alone does not provide a complete solution for robotic manipulation. The "
        "YOLO model reports an object's location in image-pixel coordinates, whereas the UR3e robot "
        "operates using physical coordinates defined relative to its base coordinate frame. Pixel "
        "coordinates cannot therefore be used directly as robot target positions. A transformation "
        "between the camera image and the robot workspace is required before the robot can approach "
        "a detected object [8]. In this project, predefined pixel-to-robot calibration "
        "correspondences are used to estimate a planar homography. This homography maps the centre "
        "of a detected bounding box from the image plane to a corresponding two-dimensional "
        "position on the robot's tabletop workspace."
    ),
    (
        "Further challenges arise when perception, coordinate transformation, grasp planning, and "
        "physical robot control are integrated into a single system. The system must accept a "
        "requested object class, reject unsupported commands, select an appropriate matching "
        "detection, estimate the object's image position, convert that position into robot "
        "coordinates, and generate a suitable pick-and-place sequence. Different objects may also "
        "require different gripper widths, tool orientations, grasp heights, and correction offsets. "
        "Furthermore, incorrect detections, invalid coordinates, ambiguous object orientations, or "
        "communication failures must not result in unintended robot motion."
    ),
    (
        "To address these challenges, this project develops a vision-guided pick-and-place system "
        "integrating a custom YOLO11 object detector, a UR3e collaborative robot, and an OnRobot RG2 "
        "gripper. The operator specifies an apple, bottle, or pen as the target object. Images "
        "captured by a fixed RGB camera are processed by the trained detection model, and detections "
        "that do not match the requested class are excluded. When multiple matching objects are "
        "present, the detection with the highest confidence is selected. Its bounding-box centre is "
        "then converted into robot coordinates using the calibrated homography."
    ),
    (
        "For elongated objects such as pens and bottles, the width-to-height ratio of the bounding "
        "box is used to estimate whether the object is positioned horizontally or vertically. This "
        "information allows the system to select an appropriate predefined tool orientation. "
        "Object-specific pixel corrections and RG2 gripping programs account for differences in "
        "shape, size, and preferred grasp location. The resulting target pose is used to generate a "
        "controlled motion sequence in which the robot approaches the object from above, descends "
        "to the grasp position, closes the gripper, lifts the object, follows a predefined transfer "
        "route, places it at a target location, and releases it."
    ),
    (
        "The project also investigates a distributed architecture in which object detection is "
        "performed on macOS and grasp information is transmitted to a ROS 2 environment operating "
        "within an Ubuntu virtual machine. The transmitted request contains the selected object "
        "class, estimated orientation, pixel position, robot-frame target coordinates, and detection "
        "confidence. The ROS 2 work is presented according to the functionality demonstrated during "
        "the project and is distinguished from the completed standalone Python and URScript control "
        "implementation."
    ),
    (
        "Operational safety is important because the system generates commands for a physical "
        "collaborative robot. The workflow therefore incorporates target validation, dry-run "
        "operation, operator confirmation, coordinate checks, low motion speeds, vertical approach "
        "and lifting motions, execution-state monitoring, and fail-closed behaviour. If the target "
        "class is unsupported, the object orientation is ambiguous, the calculated coordinates are "
        "invalid, or communication fails, the workflow terminates without automatically retrying "
        "the robot motion. These measures support controlled laboratory experimentation but do not "
        "constitute a complete industrial collision-avoidance or safety-certified control system."
    ),
]

for text in more_paragraphs:
    insert_paragraph(text)

insert_paragraph("1.1 Project Scope and Limitations", bold=True, space_after=4, keep_with_next=True)
insert_paragraph(
    "The project is intended to demonstrate real-time vision-guided robotic manipulation under "
    "controlled laboratory conditions. Its scope is limited by the use of a fixed monocular RGB "
    "camera and a predefined tabletop workspace. The pixel-to-robot transformation assumes that "
    "the working surface is approximately planar, meaning that object depth and variations in "
    "object height cannot be measured directly. The detection model supports only the three "
    "trained classes—apple, bottle, and pen—and its performance may be affected by illumination "
    "changes, partial occlusion, unfamiliar object appearances, and movement of the camera."
)
insert_paragraph(
    "In addition, the centre of the detected bounding box is used as the initial grasp location, "
    "although this point may not always correspond to the object's optimal physical grasp point. "
    "The system therefore relies on empirical object-specific correction offsets, predefined "
    "gripper parameters, fixed tool orientations, and predetermined transfer routes. It does not "
    "currently include depth sensing, three-dimensional pose estimation, generalised grasp-point "
    "prediction, dynamic obstacle avoidance, or autonomous collision-free motion planning. These "
    "constraints define the intended experimental scope and provide opportunities for future work."
)

insert_paragraph("1.2 Project Aim", bold=True, space_after=4, keep_with_next=True)
insert_paragraph(
    "The main aim of this project is to design and implement a real-time vision-guided robotic "
    "system capable of detecting, localising, grasping, and relocating selected objects using a "
    "UR3e collaborative robot equipped with an OnRobot RG2 gripper."
)

insert_paragraph("1.3 Project Objectives", bold=True, space_after=4, keep_with_next=True)
insert_paragraph("To achieve this aim, the project objectives established at the beginning of the work are:")

objectives = [
    "To establish reliable network communication between the computer and the UR3e robot controller.",
    "To develop and train a real-time object-detection model capable of identifying apples, bottles, and pens from images captured by an RGB camera.",
    "To enable an operator to specify a target object and allow the vision system to select the corresponding detection.",
    "To determine the image-pixel centre and orientation of the selected object from its detected bounding box.",
    "To calibrate the camera and robot workspace and develop a transformation from image-pixel coordinates to robot coordinates.",
    "To develop a controlled robot-motion sequence that approaches, grasps, transfers, and releases the selected object.",
    "To integrate the object-detection model, coordinate transformation, UR3e control, and RG2 gripper control into a complete pick-and-place system.",
    "To evaluate the object-detection performance, localisation accuracy, and pick-and-place capability under controlled laboratory conditions.",
    "To identify the system's technical limitations and recommend appropriate directions for future development.",
]

for item in objectives:
    insert_paragraph(item, space_after=3, bullet=True)

# Remove the unused trailing template paragraphs that otherwise produce a
# completely blank final page.
for paragraph in list(document.paragraphs)[::-1]:
    if paragraph.text.strip():
        break
    paragraph._element.getparent().remove(paragraph._element)

document.save(OUTPUT)
print(OUTPUT)
