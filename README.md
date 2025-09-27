# Python Video Frame Extractor & Image Converter

Basic GUI application (python script) for extracting frames from videos and converting image formats with support for HEIC/HEIF files.

## Features

### Video Frame Extraction
- Extract frames from multiple video formats (MP4, AVI, MOV, MKV, etc.)
- Multiple quality presets (Low, Medium, High, Original)
- Customizable frame extraction intervals
- Batch processing support
- Progress tracking with real-time status updates
- Organized output folders with quality and format indicators

### Image Conversion
- Convert between multiple image formats (JPEG, PNG, HEIC, HEIF, BMP, TIFF, WebP)
- HEIC/HEIF support with automatic format detection
- Quality presets for optimal compression:
  - Low: 60% quality, smaller file size
  - Medium: 80% quality, balanced size/quality
  - High: 95% quality, best quality
  - Original: No compression, preserves original quality
- Batch processing for multiple images
- Preview functionality with before/after comparison
- Automatic color space conversion (RGBA to RGB for JPEG)

## Requirements

- Python 3.7+
- FFmpeg (for video processing)
- Required Python packages (see requirements.txt):
  - tkinter (usually included with Python)
  - Pillow (PIL)
  - pillow-heif (for HEIC support)
  - opencv-python
  - tqdm

## Installation

### 1. Install FFmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**
1. Download FFmpeg from https://ffmpeg.org/download.html
2. Extract and add to your system PATH

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install ffmpeg
```

### 2. Install Python Dependencies

```bash
# Navigate to the project directory
cd python-video-extractor

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Running the Application

```bash
python video_frame_extractor.py
```

### Step-by-Step Guide

1. **Add Videos**: Click "Add Videos" to select one or more video files
2. **Select Output Directory**: Click "Browse" to choose where frames will be saved
3. **Choose Quality**: Select from the 4 quality presets based on your needs
4. **Set Frame Interval**: Specify how often to extract frames (1 = every frame)
5. **Start Extraction**: Click "Extract Frames" to begin processing
6. **Monitor Progress**: Watch the progress bar and status updates

### Quality Presets Explained

- **Low Quality**: Best for quick previews or when storage space is limited
- **Medium Quality**: Good balance between quality and file size
- **High Quality**: High resolution with minimal compression
- **Original Quality**: Preserves original video resolution and uses PNG format

### Frame Interval Examples

- `1`: Extract every frame (highest frame count)
- `30`: Extract every 30th frame (good for 30fps videos = 1 frame per second)
- `60`: Extract every 60th frame (good for 60fps videos = 1 frame per second)

## Output Structure

Frames are saved in the following structure with quality and format indicators:
```
output_directory/
├── video1_frames_high_JPG/
│   ├── frame_000001.jpg
│   ├── frame_000002.jpg
│   └── ...
├── video2_frames_original_PNG/
│   ├── frame_000001.png
│   └── ...
├── video3_frames_medium_JPG/
│   ├── frame_000001.jpg
│   └── ...
└── ...
```

Folder naming format: `{video_name}_frames_{quality}_{format}`
- **video_name**: Original video filename without extension
- **quality**: low, medium, high, or original
- **format**: JPG or PNG (uppercase)

## Troubleshooting

### Common Issues

1. **"FFmpeg Not Found" Error**
   - Ensure FFmpeg is installed and available in your system PATH
   - Try running `ffmpeg -version` in terminal to verify installation

2. **"Permission Denied" Error**
   - Check that you have write permissions to the output directory
   - Try selecting a different output directory

3. **"Unsupported Video Format" Error**
   - Ensure your video file is in a supported format (MP4, AVI, MOV, MKV, etc.)
   - Try converting the video to MP4 format first

4. **Application Freezes**
   - Large videos may take time to process
   - Use the "Stop" button to cancel extraction if needed
   - Consider using a lower quality preset for faster processing

### Performance Tips

- Use lower quality presets for faster extraction
- Increase frame interval to reduce the number of extracted frames
- Process videos one at a time for better system performance
- Ensure sufficient disk space in the output directory

## Technical Details

### FFmpeg Commands Used

The application uses FFmpeg with the following general command structure:
```bash
ffmpeg -i input_video -vf "select=not(mod(n,interval)),scale=width:height" -q:v quality output_pattern
```

### Supported Video Formats

- MP4, AVI, MOV, MKV, WMV, FLV, WebM, M4V
- Any format supported by your FFmpeg installation

## License

This project is open source and available under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.
