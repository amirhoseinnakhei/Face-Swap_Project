import os
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# مسیر مدل
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "face_landmarker.task")


def get_landmarks(image):
    """استخراج نقاط چهره با MediaPipe Tasks API"""
    if image is None:
        return None

    # اطمینان از فرمت درست
    if len(image.shape) == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    elif image.shape[2] == 4:
        image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)

    image = np.ascontiguousarray(image.astype(np.uint8))
    h, w = image.shape[:2]

    # تبدیل به RGB
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # ساخت گزینه‌ها
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.FaceLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1
    )

    # تشخیص
    with vision.FaceLandmarker.create_from_options(options) as landmarker:
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = landmarker.detect(mp_image)

    if not result.face_landmarks:
        return None

    face_landmarks = result.face_landmarks[0]
    points = []
    for lm in face_landmarks:
        x = int(lm.x * w)
        y = int(lm.y * h)
        points.append((x, y))

    return np.array(points, dtype=np.int32)


# نقاط دور صورت (بر اساس ایندکس‌های MediaPipe FaceMesh)
FACE_OVAL = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
    397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
    172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109
]


def get_face_oval_points(landmarks):
    return np.array([landmarks[i] for i in FACE_OVAL], dtype=np.int32)


def apply_affine_transform(src, src_tri, dst_tri, size):
    warp_mat = cv2.getAffineTransform(np.float32(src_tri), np.float32(dst_tri))
    dst = cv2.warpAffine(src, warp_mat, (size[0], size[1]), None,
                         flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REFLECT_101)
    return dst


def warp_triangle(img1, img2, t1, t2):
    r1 = cv2.boundingRect(np.float32([t1]))
    r2 = cv2.boundingRect(np.float32([t2]))

    t1_rect = [(t1[i][0] - r1[0], t1[i][1] - r1[1]) for i in range(3)]
    t2_rect = [(t2[i][0] - r2[0], t2[i][1] - r2[1]) for i in range(3)]
    t2_rect_int = [(t2[i][0] - r2[0], t2[i][1] - r2[1]) for i in range(3)]

    img1_rect = img1[r1[1]:r1[1] + r1[3], r1[0]:r1[0] + r1[2]]

    size = (r2[2], r2[3])
    img2_rect = apply_affine_transform(img1_rect, t1_rect, t2_rect, size)

    mask = np.zeros((r2[3], r2[2], 3), dtype=np.float32)
    cv2.fillConvexPoly(mask, np.int32(t2_rect_int), (1.0, 1.0, 1.0), 16, 0)

    img2_rect_crop = img2[r2[1]:r2[1] + r2[3], r2[0]:r2[0] + r2[2]]
    img2_rect_crop = img2_rect_crop * (1 - mask) + img2_rect * mask
    img2[r2[1]:r2[1] + r2[3], r2[0]:r2[0] + r2[2]] = img2_rect_crop


def rect_contains(rect, point):
    if point[0] < rect[0] or point[0] > rect[0] + rect[2]:
        return False
    if point[1] < rect[1] or point[1] > rect[1] + rect[3]:
        return False
    return True


def calculate_delaunay_triangles(rect, points):
    subdiv = cv2.Subdiv2D(rect)
    for p in points:
        subdiv.insert((float(p[0]), float(p[1])))

    triangle_list = subdiv.getTriangleList()
    delaunay_tri = []

    for t in triangle_list:
        pt1 = (int(t[0]), int(t[1]))
        pt2 = (int(t[2]), int(t[3]))
        pt3 = (int(t[4]), int(t[5]))

        if (rect_contains(rect, pt1) and rect_contains(rect, pt2)
                and rect_contains(rect, pt3)):
            indices = []
            for pt in [pt1, pt2, pt3]:
                for i, p in enumerate(points):
                    if abs(p[0] - pt[0]) < 2 and abs(p[1] - pt[1]) < 2:
                        indices.append(i)
                        break
            if len(indices) == 3 and len(set(indices)) == 3:
                delaunay_tri.append(tuple(indices))
    return delaunay_tri


def face_swap(source_img, target_img):
    """تابع اصلی Face Swap با MediaPipe Tasks"""
    if source_img is None or target_img is None:
        return None, "خطا در خوندن تصاویر!"

    source_img = np.ascontiguousarray(source_img.astype(np.uint8))
    target_img = np.ascontiguousarray(target_img.astype(np.uint8))

    source_landmarks = get_landmarks(source_img)
    target_landmarks = get_landmarks(target_img)

    if source_landmarks is None:
        return None, "در تصویر منبع هیچ چهره‌ای پیدا نشد!"
    if target_landmarks is None:
        return None, "در تصویر مقصد هیچ چهره‌ای پیدا نشد!"

    # هم‌اندازه کردن
    h, w = target_img.shape[:2]
    source_img = cv2.resize(source_img, (w, h))
    source_landmarks = get_landmarks(source_img)

    if source_landmarks is None:
        return None, "پس از تغییر اندازه، چهره‌ای پیدا نشد!"

    src_oval = get_face_oval_points(source_landmarks)
    tgt_oval = get_face_oval_points(target_landmarks)

    # اضافه کردن نقاط داخلی
    src_points = np.vstack([src_oval, source_landmarks[::10]])
    tgt_points = np.vstack([tgt_oval, target_landmarks[::10]])

    # حذف تکراری‌ها
    _, idx_s = np.unique(src_points, axis=0, return_index=True)
    _, idx_t = np.unique(tgt_points, axis=0, return_index=True)
    src_points = src_points[np.sort(idx_s)]
    tgt_points = tgt_points[np.sort(idx_t)]

    min_len = min(len(src_points), len(tgt_points))
    src_points = src_points[:min_len]
    tgt_points = tgt_points[:min_len]

    rect = cv2.boundingRect(np.float32([tgt_oval]))
    rect_x, rect_y, rect_w, rect_h = rect
    rect = (rect_x, rect_y, rect_w, rect_h)
    center = (rect_x + rect_w // 2, rect_y + rect_h // 2)

    triangles = calculate_delaunay_triangles(rect, tgt_points)

    img2_new = np.copy(target_img)
    for tri in triangles:
        t1 = [src_points[tri[0]], src_points[tri[1]], src_points[tri[2]]]
        t2 = [tgt_points[tri[0]], tgt_points[tri[1]], tgt_points[tri[2]]]
        warp_triangle(source_img, img2_new, t1, t2)

    mask = np.zeros(target_img.shape, dtype=np.uint8)
    cv2.fillConvexPoly(mask, cv2.convexHull(tgt_oval), (255, 255, 255))

    result = cv2.seamlessClone(img2_new, target_img, mask, center,
                               cv2.NORMAL_CLONE)

    return result, "موفق"