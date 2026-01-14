# Media Ads Removal Tool

A Python script to remove unwanted segments (ads, intros, outros, etc.) from media files by keeping only specified segments. The tool uses ffmpeg to extract and concatenate segments without re-encoding, preserving the original quality.

**Author:** Guy Steiff  
**Website:** [guysteiff.vercel.app](https://guysteiff.vercel.app/)  
**GitHub:** [@Guy-Steiff](https://github.com/Guy-Steiff)

## Features

- **Smart Processing**: Automatically detects format conversion needs
  - Same format (e.g., .m4a → .m4a): Uses codec copy for no quality loss
  - Different format (e.g., .m4a → .mp3): Automatically re-encodes as needed
- **No Re-encoding (when possible)**: Copies segments directly without quality loss
- **CSV-based Configuration**: Easy-to-edit CSV format for specifying segments to keep
- **Flexible Output**: Option to keep or remove intermediate files
- **Support for 'inf'**: Use 'inf' in the CSV to indicate "until end of file"
- **Command-line Interface**: Simple and intuitive CLI
- **Format Conversion**: Supports converting between different audio formats (e.g., M4A to MP3)

## Requirements

- Python 3.6+
- pandas
- ffmpeg (must be installed and available in PATH)

Install Python dependencies:
```bash
pip install pandas
```

## Usage

```bash
python media_ads_removal.py -i INPUT_FILE [-s SEGMENTS_CSV] [-k] OUTPUT_FILE
```

### Arguments

- `-i INPUT_FILE` or `--input INPUT_FILE`: Path to the input media file
- `-s SEGMENTS_CSV` or `--segments SEGMENTS_CSV`: (Optional) Path to CSV file containing segments to keep
- `-k` or `--keep`: (Optional) Keep intermediate segmentation files
- `OUTPUT_FILE`: Path to the output file (positional argument, **must include file extension**)

**Note**: The output file must have a file extension (e.g., `.m4a`, `.mp3`, `.wav`). This determines the format of both the output file and intermediate segment files.

**Default Behavior**: If `-s` is not specified, the script will process the entire media file from start to end (essentially copying it). A warning message will be displayed showing the expected CSV format.

### Examples

Basic usage with segments CSV (removes intermediate files after processing):
```bash
python media_ads_removal.py -i input.m4a -s segments.csv output_clean.m4a
```

Keep intermediate files for debugging:
```bash
python media_ads_removal.py -i input.m4a -s segments.csv -k output_clean.m4a
```

Process entire file without segments CSV (copies entire media):
```bash
python media_ads_removal.py -i input.m4a output_clean.m4a
```

## CSV Format

The CSV file must follow this structure:

```csv
segment, start, end
1,"00:00:00,000","00:10:33,700"
2,"00:11:33,700","00:20:10,779"
3,"00:21:11,399","00:26:52,160"
4,"00:27:51,860","01:11:50,579"
5,"01:12:38,619","01:41:06,300"
6,"01:41:56,460",inf
```

### CSV Details

- **Header**: Must contain `segment, start, end`
- **segment**: Segment number (integer)
- **start**: Start timestamp in format `HH:MM:SS,mmm` (note: comma before milliseconds)
- **end**: End timestamp in format `HH:MM:SS,mmm` or `inf`
- **Double quotes**: Required around timestamps to preserve the comma separator
- **inf**: Use `inf` for the end timestamp to indicate "until the end of the media file"

### Timestamp Format

Timestamps must use the format: `HH:MM:SS,mmm`
- `HH`: Hours (00-99)
- `MM`: Minutes (00-59)
- `SS`: Seconds (00-59)
- `mmm`: Milliseconds (000-999)
- Note: Use comma (`,`) as separator before milliseconds, not a period

Examples:
- `00:00:00,000` - Start of file
- `00:11:12,659` - 11 minutes, 12 seconds, 659 milliseconds
- `01:41:56,460` - 1 hour, 41 minutes, 56 seconds, 460 milliseconds

## Output

The script will:
1. Extract each segment specified in the CSV file
2. Concatenate all segments into the final output file
3. Optionally clean up intermediate files (unless `-k` is specified)

### Files Created

When processing, the following files are created in the output directory:

- `segN.ext`: Individual segment files (N = segment number, .ext matches output file extension)
- `segments.txt`: List of segment files for ffmpeg concatenation
- `commands.txt`: Log of all ffmpeg commands executed
- `OUTPUT_FILE`: Final concatenated output file

**Note**: The segment files will use the same extension as your output file. For example:
- If output is `output.m4a`, segments will be `seg1.m4a`, `seg2.m4a`, etc.
- If output is `output.mp3`, segments will be `seg1.mp3`, `seg2.mp3`, etc.

If `-k` is **not** specified, only the final output file is kept. All intermediate files are removed.

If `-k` **is** specified, all files are preserved for inspection or debugging.

## How It Works

1. **Duration Detection**: Uses `ffprobe` to detect the input media file's duration
2. **CSV Parsing**: Reads the segments CSV and converts timestamps to seconds
3. **'inf' Replacement**: Replaces any `inf` values with the actual media duration
4. **Format Detection**: Compares input and output file extensions
   - **Same format**: Uses `ffmpeg -c:a copy` to extract segments without re-encoding (fast, no quality loss)
   - **Different format**: Uses ffmpeg to extract and re-encode segments to the target format (slower, some quality loss)
5. **Segment Extraction**: Extracts each specified segment
6. **Concatenation**: Uses `ffmpeg concat` demuxer to merge segments
7. **Cleanup**: Optionally removes intermediate files

### Format Conversion Examples

**No Re-encoding (same format)**:
```bash
# M4A to M4A - uses codec copy
python media_ads_removal.py -i input.m4a -s segments.csv output.m4a
```

**With Re-encoding (format conversion)**:
```bash
# M4A to MP3 - automatically re-encodes
python media_ads_removal.py -i input.m4a -s segments.csv output.mp3

# M4A to WAV - automatically re-encodes
python media_ads_removal.py -i input.m4a -s segments.csv output.wav
```

The script will automatically detect the format difference and inform you:
- `Note: Same format (.m4a), using codec copy (no quality loss)`
- `Note: Format conversion detected (.m4a -> .mp3) - Audio will be re-encoded (some quality loss may occur)`

## Tips

- The segments in the CSV represent the portions you want to **keep**, not remove
- To remove ads, specify the timestamps of content before and after each ad
- Use video editing software or media players to identify precise timestamps
- For best quality, output to the same format as the input (uses codec copy, no re-encoding)
- Format conversion is supported but will result in some quality loss due to re-encoding
- If you need specific encoding settings, modify the ffmpeg commands in the script

## Example Workflow

1. Open your media file in a player (e.g., VLC, MPV)
2. Note down the timestamps where content (not ads) begins and ends
3. Create a CSV file with these segments
4. Run the script
5. Enjoy your ad-free media!

## Troubleshooting

**Error: ffmpeg/ffprobe not found**
- Install ffmpeg: `sudo apt install ffmpeg` (Ubuntu/Debian) or download from ffmpeg.org

**Error: Input file not found**
- Check the path to your input file
- Use absolute paths if relative paths don't work

**Error: CSV parsing issues**
- Ensure timestamps are wrapped in double quotes
- Check that comma (`,`) is used before milliseconds, not period (`.`)
- Verify the CSV header matches: `segment, start, end`

**Segments don't align properly**
- Verify timestamps in your CSV are accurate
- Use a media player to double-check the exact timestamps
- Ensure segments don't overlap

## License

This tool is provided as-is for personal use.

