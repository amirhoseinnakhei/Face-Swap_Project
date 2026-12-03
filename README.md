<div align="center">

# 🎭 Face Swap Studio

### A Landmark-Driven Face Swapping Web Application

<p align="center">
  <em>Detect &nbsp;·&nbsp; Triangulate &nbsp;·&nbsp; Warp &nbsp;·&nbsp; Blend</em>
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white"></a>
  <a href="https://flask.palletsprojects.com/"><img alt="Flask" src="https://img.shields.io/badge/Flask-3.x-000000?style=for-the-badge&logo=flask&logoColor=white"></a>
  <a href="https://opencv.org/"><img alt="OpenCV" src="https://img.shields.io/badge/OpenCV-4.x-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white"></a>
  <br>
  <a href="https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker"><img alt="MediaPipe" src="https://img.shields.io/badge/MediaPipe-Face%20Landmarker-00A98F?style=for-the-badge&logo=google&logoColor=white"></a>
  <a href="https://numpy.org/"><img alt="NumPy" src="https://img.shields.io/badge/NumPy-Array%20Computing-4D77CF?style=for-the-badge&logo=numpy&logoColor=white"></a>
</p>

<p align="center">
  <em>A hands-on computer vision project built with Python, OpenCV, MediaPipe and Flask.</em>
</p>

<p align="center">
  <a href="#-overview"><b>Overview</b></a> &nbsp;·&nbsp;
  <a href="#-features"><b>Features</b></a> &nbsp;·&nbsp;
  <a href="#-how-it-works"><b>How It Works</b></a> &nbsp;·&nbsp;
  <a href="#-getting-started"><b>Getting Started</b></a> &nbsp;·&nbsp;
  <a href="#-limitations"><b>Limitations</b></a> &nbsp;·&nbsp;
  <a href="#-roadmap"><b>Roadmap</b></a>
</p>

</div>

---

## 📑 Table of Contents

- [✨ Overview](#-overview)
- [🚀 Features](#-features)
- [🧠 How It Works](#-how-it-works)
- [🧰 Tech Stack](#-tech-stack)
- [📂 Project Structure](#-project-structure)
- [⚙️ Getting Started](#-getting-started)
- [🖱️ Using the App](#️-using-the-app)
- [🖼️ Example Results](#️-example-results)
- [🛡️ Input Validation & Error Handling](#️-input-validation--error-handling)
- [⚠️ Limitations](#️-limitations)
- [🔍 Implementation Notes & Known Improvements](#-implementation-notes--known-improvements)
- [🛣️ Roadmap](#️-roadmap)
- [📚 References](#-references)
- [👨‍💻 Author](#-author)
- [📄 License & Responsible Use](#-license--responsible-use)

---

## ✨ Overview

**Face Swap Studio** is a web application that transfers a face from a **source image** onto a **target image** using a classical, landmark-based computer vision pipeline.

Instead of relying on a custom end-to-end face-swapping neural network, the project deliberately exposes each stage of the process so that the underlying techniques remain inspectable and educational:

1. **Detect** facial landmarks with MediaPipe Face Landmarker.
2. **Triangulate** a mesh over selected target-face points using Delaunay subdivision.
3. **Warp** corresponding source triangles into place with affine transformations.
4. **Blend** the warped face into the target image using Poisson-based seamless cloning.

The project is intended for **learning, experimentation, and demonstrating core computer vision techniques**. It is not designed for production deployment or for processing real-world media without consent.

---

## 🚀 Features

| | Feature | Description |
|:---:|---|---|
| 🎯 | **Facial landmark detection** | Uses MediaPipe Face Landmarker, which returns 478 landmarks per detected face |
| 🔺 | **Delaunay triangulation** | Uses OpenCV `cv2.Subdiv2D` to create a triangular mesh |
| 🔄 | **Affine warping** | Maps source triangles to corresponding target triangles |
| 🎨 | **Seamless blending** | Uses `cv2.seamlessClone` with `cv2.NORMAL_CLONE` |
| 🌐 | **Flask web app** | Accepts source and target images through a web form |
| 🛡️ | **Input checks** | Verifies required uploads, filename extensions, and image readability |
| 💾 | **Result storage** | Saves uploaded images and processed output in project folders |
| 📥 | **Download endpoint** | Provides a route for downloading the generated result |

> **UI note:** Drag-and-drop, live previews, responsive styling, and loading animations depend on the actual HTML/CSS/JavaScript files. They are not assumed here unless implemented in the frontend included in the repository.

---

## 🧠 How It Works

```mermaid
flowchart TD
    A[Source image] --> C[MediaPipe Face Landmarker]
    B[Target image] --> D[MediaPipe Face Landmarker]
    C --> E[Source landmark points]
    D --> F[Target landmark points]
    E --> G[Corresponding triangles]
    F --> H[Delaunay triangulation]
    H --> G
    G --> I[Affine transformation]
    I --> J[Warped face region]
    B --> K[Target image]
    J --> L[Poisson blending]
    K --> L
    L --> M[Final swapped image]

    classDef input fill:#e8f4fd,stroke:#3776AB,stroke-width:2px,color:#1a3a5c;
    classDef stage fill:#fff4e6,stroke:#e8a04e,stroke-width:2px,color:#6b4a1a;
    classDef output fill:#e6f9f0,stroke:#00A98F,stroke-width:2px,color:#1a6b5c;

    class A,B input;
    class C,D,E,F,G,H,I,J,K,L stage;
    class M output;
```

### 1. Facial Landmark Detection

`get_landmarks()` in `face_swap.py` prepares the image for MediaPipe:

- Converts grayscale or BGRA images to BGR when needed.
- Converts BGR to RGB for MediaPipe.
- Runs `FaceLandmarker` in image mode.
- Converts normalized landmark coordinates into pixel coordinates.

The current configuration uses `num_faces=1`, so only one face is processed in each image.

### 2. Landmark Selection

The model provides **478** facial landmarks. The implementation does **not** pass all 478 points directly into triangulation.

Instead, it combines:

- A selected set of face-oval landmarks (`FACE_OVAL`).
- A sampled subset of interior landmarks using a step of 10:

```python
source_landmarks[::10]
target_landmarks[::10]
```

This selected point set is used to construct the mesh.

### 3. Delaunay Triangulation

`calculate_delaunay_triangles()` uses OpenCV's `cv2.Subdiv2D` to triangulate the selected target-face points. The resulting triangle indices are then used to retrieve corresponding source and target triangles.

### 4. Affine Transformation & Triangle Warping

For each triangle, `warp_triangle()`:

- Calculates the triangle's bounding rectangle.
- Converts triangle vertices to local rectangle coordinates.
- Computes an affine transform using `cv2.getAffineTransform`.
- Warps the source patch with `cv2.warpAffine`.
- Uses a triangle mask to place the warped patch into the target canvas.

### 5. Poisson Blending

After the triangle patches have been warped, the application creates a convex-hull mask around the target face and calls:

```python
result = cv2.seamlessClone(
    img2_new,
    target_img,
    mask,
    center,
    cv2.NORMAL_CLONE
)
```

This gradient-domain blending step helps reduce visible seams and harmonize the inserted region with the target image. Results still depend on image quality, pose, expression, and lighting.

---

## 🧰 Tech Stack

| Technology | Role |
|---|---|
| **Python** | Main programming language |
| **Flask** | Web server, upload handling, and page rendering |
| **OpenCV** | Image processing, triangulation, affine warping, and blending |
| **MediaPipe Tasks** | Facial landmark detection |
| **NumPy** | Numerical operations and landmark arrays |
| **HTML / CSS / JavaScript** | Frontend interface |

Use the dependency versions recorded in `requirements.txt` for a reproducible setup. If that file is not present in the repository yet, create it from a tested environment before publishing.

---

## 📂 Project Structure

```text
face-swap-studio/
├── app.py                  # Flask application entry point
├── face_swap.py            # Core face-swap pipeline
├── face_landmarker.task    # MediaPipe model file
├── requirements.txt        # Pinned dependencies
├── templates/
│   ├── index.html          # Upload form
│   └── result.html         # Result display
├── static/
│   ├── style.css           # Frontend styling
│   ├── uploads/            # Uploaded images
│   └── results/            # Generated outputs
└── screenshots/
    ├── source.jpg          # Sample source
    ├── target.jpg          # Sample target
    └── result.jpg          # Sample output
```

This is the intended project layout. Include the frontend files, dependency file, and sample images in the repository if they are part of your implementation. The MediaPipe model file must also be available locally at the path expected by `face_swap.py`.

---

## ⚙️ Getting Started

### Requirements

- Python **3.11** or later, subject to compatibility with the installed MediaPipe release
- `pip`
- A modern web browser
- The MediaPipe Face Landmarker model file

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/face-swap-studio.git
cd face-swap-studio
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Create and activate a virtual environment

<details open>
<summary><b>Windows</b></summary>

```bash
python -m venv venv
venv\Scripts\activate
```
</details>

<details open>
<summary><b>Linux / macOS</b></summary>

```bash
python3 -m venv venv
source venv/bin/activate
```
</details>

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If you do not have a `requirements.txt` file yet, install the direct dependencies:

```bash
pip install Flask opencv-python mediapipe numpy
```

After confirming the application works in that environment, record the tested versions:

```bash
pip freeze > requirements.txt
```

### 4. Download the MediaPipe model

Download the official Face Landmarker model and place it in the project root using the exact filename `face_landmarker.task`.

<p align="center">
  <a href="https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"><b>⬇ Download Face Landmarker model</b></a>
</p>

The file location must match `MODEL_PATH` in `face_swap.py`.

### 5. Run the application

```bash
python app.py
```

Open the application in your browser:

```
http://127.0.0.1:5000
```

> ⚠️ **Development security:** The current `app.py` starts Flask with `debug=True` and `host='0.0.0.0'`. Debug mode is intended for local development only. Disable it and use a production WSGI server before deploying the application publicly.

---

## 🖱️ Using the App

1. Choose a **Source** image — the image containing the face you want to transfer.
2. Choose a **Target** image — the image whose face region will be replaced.
3. Submit the form to start processing.
4. If processing succeeds, the result page is rendered.
5. Use the application's download route to retrieve the output image.

---

## 🖼️ Example Results

<div align="center">

| Source | Target | Result |
|:---:|:---:|:---:|
| <img width="300" height="400" alt="Source image" src="https://github.com/user-attachments/assets/8b56b040-d6ea-46a4-8899-234d453c73eb"> | <img width="387" height="516" alt="Target image" src="https://github.com/user-attachments/assets/64a1daf8-79d9-41b1-8803-3711e6a2f2cc"> | <img width="300" height="400" alt="Result image" src="https://github.com/user-attachments/assets/ef86c94c-3541-4a19-b9ff-2112a4f896d3"> |

</div>

> 💡 To showcase your own results, replace the image URLs above with links to your own sample outputs.

---

## 🛡️ Input Validation & Error Handling

The current Flask backend checks:

- Whether both `source` and `target` fields exist in the request.
- Whether either uploaded filename is empty.
- Whether each filename has an allowed extension.
- Whether OpenCV can read each saved image.
- Whether `face_swap()` returns a valid result.

Allowed extensions in the current code:

```python
ALLOWED_EXT = {'jpg', 'jpeg', 'png', 'bmp'}
```

The current request-size limit is **16 MiB**:

```python
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
```

> 🔒 **Important:** This is a limit on the **total request payload**, not a separate 16 MiB allowance for each image. Extension checks alone do not prove that an uploaded file contains a valid or safe image.

---

## ⚠️ Limitations

| Category | Details |
|---|---|
| 🧑 **Single-face processing** | MediaPipe is configured with `num_faces=1` |
| 🔄 **Profile and angled faces** | Landmark detection and geometric alignment may become less reliable |
| 🙈 **Occlusions** | Hair, hands, glasses, or other objects covering facial features can affect landmark detection |
| 💡 **Lighting differences** | Strongly different illumination can make the blend look unnatural |
| 😄 **Expression mismatch** | Large differences in facial expression may produce geometric distortion |
| 📐 **Low-resolution images** | Poor image quality can reduce landmark accuracy |
| 🖼️ **Source resizing** | The current implementation resizes the source image to the target dimensions before processing. This may change the source image's original aspect ratio |

---

## 🔍 Implementation Notes & Known Improvements

The following points are worth addressing before treating the implementation as production-ready:

1. **Preserve landmark correspondence when removing duplicates.** The current code applies `np.unique` independently to source and target point arrays, then truncates them to the same length. In some cases, this can break the intended source-to-target point pairing and create incorrect triangle mappings. Deduplicate paired points together while preserving their shared indices.
2. **Validate points before Delaunay insertion.** Points passed to `cv2.Subdiv2D` should lie within the triangulation rectangle. Add bounds checks and handle insertion errors.
3. **Validate image content and dimensions.** Extension checks are not sufficient. Consider explicit image decoding checks and pixel-count limits.
4. **Harden file handling.** Generate unique server-side filenames, avoid collisions, and implement a cleanup policy for uploaded and generated files.
5. **Protect deployment.** Turn off Flask debug mode and use an appropriate production server for public hosting.

---

## 🛣️ Roadmap

- [ ] Preserve paired landmark correspondence during deduplication
- [ ] Add robust bounds checks for Delaunay input points
- [ ] Preserve source aspect ratio during preprocessing
- [ ] Add automated tests for invalid uploads and missing faces
- [ ] Improve color correction before blending
- [ ] Support multiple faces
- [ ] Add batch processing
- [ ] Add result history and file cleanup
- [ ] Provide a documented API
- [ ] Improve deployment and security configuration

---

## 📚 References

- [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker)
- [OpenCV Documentation](https://docs.opencv.org/)
- [OpenCV Subdiv2D](https://docs.opencv.org/4.x/df/dbf/classcv_1_1Subdiv2D.html)
- [OpenCV seamlessClone](https://docs.opencv.org/4.x/df/da0/group__photo__clone.html)
- [Flask Documentation](https://flask.palletsprojects.com/)
- Pérez, P., Gangnet, M., & Blake, A. (2003). *Poisson Image Editing*. ACM Transactions on Graphics, 22(3), 313–318.

---

## 👨‍💻 Author

**Amirhossein Nakhai**

---

## 📄 License & Responsible Use

This project is provided for educational and research purposes. No explicit open-source license is specified here; add a `LICENSE` file before describing the repository as open source or granting reuse permissions.

> ⚠️ Only process images you have the right to use. Respect the privacy, consent, and applicable rights of people depicted in uploaded images. Review the licenses and terms of third-party libraries and models before redistribution or commercial use.

---

<div align="center">

<em>Built to explore the fundamentals of computer vision.</em>

⭐ If you find this project useful, consider giving the repository a star.

</div>
