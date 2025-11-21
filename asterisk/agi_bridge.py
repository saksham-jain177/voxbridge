"""
Asterisk AGI Bridge: Connects Asterisk calls to VoxBridge API.
This script runs as an AGI application and handles call processing.
"""
import os
import sys
import requests
import tempfile
import subprocess
from pathlib import Path


# Configuration
VOXBRIDGE_API_URL = os.getenv("VOXBRIDGE_API_URL", "http://127.0.0.1:8000")
RECORD_DURATION = 30  # seconds
RECORD_FORMAT = "wav"  # wav, gsm, etc.


def read_agi_variable(name: str) -> str:
    """
    Read AGI variable from stdin.
    """
    sys.stdout.write(f"GET VARIABLE {name}\n")
    sys.stdout.flush()
    line = sys.stdin.readline().strip()
    if line.startswith("200 result="):
        return line.split("=", 1)[1].strip('"')
    return ""


def write_agi_response(message: str):
    """
    Write AGI response.
    """
    sys.stdout.write(f"VERBOSE \"{message}\" 1\n")
    sys.stdout.flush()


def record_call(output_path: str, duration: int = RECORD_DURATION) -> bool:
    """
    Record call audio using AGI RECORD FILE command.
    
    Args:
        output_path: Path to save recording
        duration: Maximum recording duration in seconds
    
    Returns:
        True if recording successful
    """
    try:
        # AGI RECORD FILE command
        sys.stdout.write(f"RECORD FILE {output_path} {RECORD_FORMAT} \"\" {duration} #\n")
        sys.stdout.flush()
        
        line = sys.stdin.readline().strip()
        if "200 result=" in line:
            result = line.split("=", 1)[1]
            if result.startswith("0"):
                return True
        
        return False
    
    except Exception as e:
        write_agi_response(f"Recording error: {e}")
        return False


def process_call():
    """
    Main AGI function: Record call, send to VoxBridge API, play response.
    """
    write_agi_response("VoxBridge AGI: Starting call processing")
    
    # Get call information
    caller_id = read_agi_variable("CALLERID(num)")
    channel = read_agi_variable("CHANNEL")
    
    write_agi_response(f"Call from {caller_id} on {channel}")
    
    # Record audio
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_record:
        record_path = tmp_record.name
    
    write_agi_response("Recording audio...")
    if not record_call(record_path, RECORD_DURATION):
        write_agi_response("Recording failed or cancelled")
        return
    
    if not os.path.exists(record_path) or os.path.getsize(record_path) == 0:
        write_agi_response("No audio recorded")
        return
    
    write_agi_response(f"Recorded {os.path.getsize(record_path)} bytes")
    
    # Send to VoxBridge API
    try:
        write_agi_response("Sending to VoxBridge API...")
        
        with open(record_path, "rb") as f:
            files = {"file": (os.path.basename(record_path), f, "audio/wav")}
            response = requests.post(
                f"{VOXBRIDGE_API_URL}/process_audio",
                files=files,
                timeout=120
            )
        
        if response.status_code == 200:
            # Save response audio
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False, delete_on_close=False) as tmp_output:
                tmp_output.write(response.content)
                output_path = tmp_output.name
            
            write_agi_response("Processing complete. Playing response...")
            
            # Play response using AGI STREAM FILE
            sys.stdout.write(f"STREAM FILE {output_path} \"\"\n")
            sys.stdout.flush()
            sys.stdin.readline()  # Read response
            
            # Cleanup
            if os.path.exists(output_path):
                os.unlink(output_path)
        else:
            write_agi_response(f"API error: {response.status_code}")
    
    except requests.exceptions.RequestException as e:
        write_agi_response(f"API request failed: {e}")
    except Exception as e:
        write_agi_response(f"Error: {e}")
    finally:
        # Cleanup recording
        if os.path.exists(record_path):
            os.unlink(record_path)


def transcribe_only():
    """
    AGI function: Record and transcribe only (no TTS).
    """
    write_agi_response("VoxBridge AGI: Transcribe only mode")
    
    # Record audio
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_record:
        record_path = tmp_record.name
    
    if not record_call(record_path, RECORD_DURATION):
        write_agi_response("Recording failed")
        return
    
    # Send to API
    try:
        with open(record_path, "rb") as f:
            files = {"file": (os.path.basename(record_path), f, "audio/wav")}
            response = requests.post(
                f"{VOXBRIDGE_API_URL}/transcribe_and_correct",
                files=files,
                timeout=60
            )
        
        if response.status_code == 200:
            data = response.json()
            transcript = data.get("corrected_transcript", "No transcript")
            write_agi_response(f"Transcript: {transcript}")
            
            # Say transcript (basic TTS via SayAlpha or SayPhonetic)
            # Note: Asterisk's SayAlpha is limited, consider using external TTS
            sys.stdout.write(f"SAY ALPHA \"{transcript[:50]}\" \"\"\n")  # Limit length
            sys.stdout.flush()
            sys.stdin.readline()
    
    except Exception as e:
        write_agi_response(f"Error: {e}")
    finally:
        if os.path.exists(record_path):
            os.unlink(record_path)


if __name__ == "__main__":
    # AGI scripts receive commands via stdin and send responses via stdout
    # Check command line argument for mode
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        if mode == "transcribe_only":
            transcribe_only()
        else:
            process_call()
    else:
        process_call()

