# ✂️ AntigravityCutter

**AntigravityCutter** is a lightweight, Python-based tool for **lossless video and audio cutting**.
Start specifically to handle precision cuts when automation fails, or when you just want to trim a file quickly without re-encoding.

## 🚀 Key Features

*   **Lossless Processing:** Uses FFmpeg `-c copy` to cut files instantly without quality loss.
*   **Simple & Dark UI:** Clean, distraction-free interface (inspired by AutoSplitTagger).
*   **Manual Control:** Define exact Start/End timestamps and label your segments.
*   **Batch Segments:** Add multiple cut points and export them all at once.
*   **Portable:** Comes with bundled FFmpeg binaries in `bin/`.

## 🛠️ Usage

1.  **Run the App:**
    ```bash
    python main.py
    ```
2.  **Workflow:**
    *   Click **Open Media File** to load a video or audio file.
    *   Enter **Start** and **End** times (Format: `HH:MM:SS` or `SS.ms`).
    *   (Optional) Enter a **Label** for the filename suffix.
    *   Click **Add Segment**. Repeat for multiple cuts.
    *   Click **EXPORT CUTS** to generate new files in the same directory.

## 📦 Requirements

*   Python 3.x
*   PyQt6
*   FFmpeg (Included in `bin/` or system PATH)

## 🤝 Relationship with AutoSplitTagger
This tool complements **AutoSplitTagger**. While AST handles automated bulk extraction from Disc Images, **AntigravityCutter** handles precise manual trimming for single files.
