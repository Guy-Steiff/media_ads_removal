#!/usr/bin/env python3
"""
Media Ads Removal Script

This script removes unwanted segments from media files by keeping only specified segments.
It uses ffmpeg to extract segments without re-encoding, then concatenates them.

Author: Guy Steiff
Website: https://guysteiff.vercel.app/
GitHub: https://github.com/Guy-Steiff

Usage:
    python media_ads_removal.py -i INPUT_FILE [-s SEGMENTS_CSV] [-k] OUTPUT_FILE

Arguments:
    -i INPUT_FILE     Path to the input media file
    -s SEGMENTS_CSV   Path to CSV file containing segments to keep (optional)
    -k                Keep intermediate files (optional)
    OUTPUT_FILE       Path to the output file (positional argument)

CSV Format:
    segment, start, end
    1,"00:00:00,000","00:10:33,700"
    2,"00:11:33,700","00:20:10,779"
    ...
    N,"HH:MM:SS,mmm",inf

    or
    segment, start, end
    1,"00:00:00,000","00:10:33,700"
    2,"00:21:11,399",inf

Note: 'inf' in the end timestamp means "until the end of the media file"
"""

import argparse
import os
import sys
import subprocess
import pandas as pd


def parse_timestamp_to_seconds(timestamp_str):
    """
    Convert timestamp in format HH:MM:SS,mmm to seconds.

    Args:
        timestamp_str: Timestamp string in format "HH:MM:SS,mmm"

    Returns:
        Float representing total seconds
    """
    h, m, s_ms = timestamp_str.split(':')
    s, ms = s_ms.split(',')
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def get_media_duration(file_path):
    """
    Get the duration of a media file in seconds using ffprobe.

    Args:
        file_path: Path to the media file

    Returns:
        Float representing duration in seconds
    """
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", file_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(f"Failed to get media duration: {result.stderr}")

    return float(result.stdout.strip())


def load_segments_from_csv(csv_path, duration_seconds):
    """
    Load segments from CSV file and convert timestamps to seconds.

    Args:
        csv_path: Path to the CSV file
        duration_seconds: Duration of the media file (used to replace 'inf')

    Returns:
        DataFrame with columns: segment, start, end, start_seconds, end_seconds
    """
    # Read CSV, handling spaces after commas in header
    df = pd.read_csv(csv_path, skipinitialspace=True)

    # Initialize seconds columns
    df['start_seconds'] = 0.0
    df['end_seconds'] = 0.0

    # Convert timestamps to seconds
    for idx, row in df.iterrows():
        # Remove quotes if present
        start_ts = str(row['start']).strip('"')
        end_ts = str(row['end']).strip('"')

        df.at[idx, 'start_seconds'] = parse_timestamp_to_seconds(start_ts)

        if end_ts == 'inf':
            df.at[idx, 'end_seconds'] = duration_seconds
        else:
            df.at[idx, 'end_seconds'] = parse_timestamp_to_seconds(end_ts)

    return df


def extract_and_concatenate_segments(input_file, segments_df, output_file, keep_intermediates=False):
    """
    Extract segments from input file and concatenate them.

    Args:
        input_file: Path to input media file
        segments_df: DataFrame with segment information
        output_file: Path to output file (must include file extension)
        keep_intermediates: Whether to keep intermediate files

    Returns:
        Final output file path
    """
    # Create output directory
    output_dir = os.path.dirname(os.path.abspath(output_file))
    os.makedirs(output_dir, exist_ok=True)

    # Get output file extension (should already be validated in main)
    output_ext = os.path.splitext(output_file)[1].lower()
    input_ext = os.path.splitext(input_file)[1].lower()

    # Determine if we need to re-encode (format conversion) or can just copy
    # Common compatible pairs: .m4a/.mp4, .mp3/.mp3, etc.
    need_reencode = output_ext != input_ext

    if need_reencode:
        print(f"Note: Format conversion detected ({input_ext} -> {output_ext})")
        print("      Audio will be re-encoded (some quality loss may occur)")
    else:
        print(f"Note: Same format ({input_ext}), using codec copy (no quality loss)")

    # Prepare paths for intermediate files
    commands_file = os.path.join(output_dir, 'commands.txt')
    segments_list_file = os.path.join(output_dir, 'segments.txt')

    segment_files = []

    with open(commands_file, 'w') as cmd_file:
        # Extract each segment
        for idx, row in segments_df.iterrows():
            start_seconds = row['start_seconds']
            end_seconds = row['end_seconds']

            # Generate segment filename with same extension as output
            segment_num = int(row['segment'])
            segment_file = os.path.join(output_dir, f'seg{segment_num}{output_ext}')
            segment_files.append(segment_file)

            # Extract segment using ffmpeg
            if need_reencode:
                # Re-encode for format conversion
                cmd_extract = [
                    'ffmpeg', '-y',  # -y to overwrite if exists
                    '-i', input_file,
                    '-vn',  # no video
                    '-ss', str(start_seconds),
                    '-to', str(end_seconds),
                    segment_file
                ]
            else:
                # Copy without re-encoding (same format)
                cmd_extract = [
                    'ffmpeg', '-y',  # -y to overwrite if exists
                    '-i', input_file,
                    '-vn',  # no video
                    '-c:a', 'copy',  # copy audio only, no re-encoding
                    '-ss', str(start_seconds),
                    '-to', str(end_seconds),
                    segment_file
                ]

            cmd_file.write(' '.join(cmd_extract) + '\n')

            print(f"Extracting segment {segment_num}: {start_seconds:.3f}s to {end_seconds:.3f}s")
            result = subprocess.run(cmd_extract, check=True, capture_output=True)

        # Create segments list file for concatenation
        with open(segments_list_file, 'w') as seg_list:
            for seg_file in segment_files:
                seg_list.write(f"file '{seg_file}'\n")

        # Concatenate segments
        if need_reencode:
            # Already re-encoded segments, can use copy for concatenation
            cmd_concat = [
                'ffmpeg', '-y',
                '-f', 'concat',
                '-safe', '0',
                '-i', segments_list_file,
                '-c', 'copy',  # segments are already in target format
                output_file
            ]
        else:
            # Same format throughout, use copy
            cmd_concat = [
                'ffmpeg', '-y',
                '-f', 'concat',
                '-safe', '0',
                '-i', segments_list_file,
                '-c', 'copy',  # copy without re-encoding
                output_file
            ]

        cmd_file.write(' '.join(cmd_concat) + '\n')

        print(f"Concatenating {len(segment_files)} segments...")
        subprocess.run(cmd_concat, check=True, capture_output=True)

    print(f"Output file created: {output_file}")

    # Clean up intermediate files if requested
    if not keep_intermediates:
        print("Cleaning up intermediate files...")
        for seg_file in segment_files:
            if os.path.exists(seg_file):
                os.remove(seg_file)
        if os.path.exists(segments_list_file):
            os.remove(segments_list_file)
        if os.path.exists(commands_file):
            os.remove(commands_file)
        print("Cleanup complete.")
    else:
        print(f"Intermediate files kept in: {output_dir}")

    return output_file


def main():
    parser = argparse.ArgumentParser(
        description='Remove ads/unwanted segments from media files by keeping specified segments.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # With segments CSV file (recommended):
    python media_ads_removal.py -i input.m4a -s segments.csv output_clean.m4a
    python media_ads_removal.py -i input.m4a -s segments.csv -k output_clean.m4a
    
    # Without segments CSV (processes entire file):
    python media_ads_removal.py -i input.m4a output_clean.m4a

CSV Format:
    segment, start, end
    1,"00:00:00,000","00:10:33,700"
    2,"00:11:33,700","00:20:10,779"
    ...
        """
    )

    parser.add_argument('-i', '--input', required=True, help='Input media file path')
    parser.add_argument('-s', '--segments', required=False, help='CSV file with segments to keep (optional)')
    parser.add_argument('-k', '--keep', action='store_true',
                        help='Keep intermediate segmentation files')
    parser.add_argument('output', help='Output file path')

    args = parser.parse_args()

    # Validate input files exist
    if not os.path.exists(args.input):
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    if args.segments and not os.path.exists(args.segments):
        print(f"Error: Segments CSV file not found: {args.segments}", file=sys.stderr)
        sys.exit(1)

    # Validate output is not an existing directory
    if os.path.isdir(args.output):
        print(f"Error: Output must be a file path, not a directory: {args.output}", file=sys.stderr)
        print(f"Example: {os.path.join(args.output, 'output_clean.m4a')}", file=sys.stderr)
        sys.exit(1)

    # Validate output file has an extension
    output_ext = os.path.splitext(args.output)[1]
    if not output_ext:
        print(f"Error: Output file must have a file extension (e.g., .m4a, .mp3, .wav)", file=sys.stderr)
        print(f"Example: {args.output}.m4a", file=sys.stderr)
        sys.exit(1)

    try:
        # Get media duration
        print(f"Reading input file: {args.input}")
        duration = get_media_duration(args.input)
        print(f"Media duration: {duration:.2f} seconds")

        # Load segments from CSV or create default segment
        if args.segments:
            print(f"Loading segments from: {args.segments}")
            segments_df = load_segments_from_csv(args.segments, duration)
            print(f"Loaded {len(segments_df)} segment(s)")
        else:
            # No segments file provided, use entire media file
            print("=" * 70)
            print("WARNING: No segments file provided (-s option not specified)")
            print()
            print("Expected CSV format:")
            print("  segment, start, end")
            print('  1,"00:00:00,000","00:10:33,700"')
            print('  2,"00:11:33,700","00:20:10,779"')
            print('  3,"00:21:11,399","00:26:52,160"')
            print('  ...')
            print('  N,"HH:MM:SS,mmm","HH:MM:SS,mmm"')
            print()
            print('  or:')
            print('  1,"00:00:00,000","00:10:33,700"')
            print('  2,"00:21:11,399",inf')
            print()
            print("Note: 'inf' means until end of media file")
            print()
            print("DEFAULTING TO: Processing entire media from 0 to end")
            print("=" * 70)
            print()

            # Create a default dataframe with a single segment covering the entire media
            segments_df = pd.DataFrame({
                'segment': [1],
                'start': ['00:00:00,000'],
                'end': ['inf'],
                'start_seconds': [0.0],
                'end_seconds': [duration]
            })
            print(f"Using default segment: entire media file (0.0s to {duration:.2f}s)")

        # Extract and concatenate segments
        final_output = extract_and_concatenate_segments(
            args.input,
            segments_df,
            args.output,
            args.keep
        )

        print(f"Done! Output file: {final_output}")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()