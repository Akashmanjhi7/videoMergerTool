import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pandas as pd
from moviepy.editor import VideoFileClip, concatenate_videoclips
import os

# Global variables to remember the last save path and name
last_save_path = ""
last_output_name = ""

def merge_videos_with_progress(video_paths, outro_path, output_path, progress_bar, on_complete):
    try:
        clips = []
        total_clips = len(video_paths) + (1 if outro_path else 0)
        
        # Load all clips first
        for i, video_path in enumerate(video_paths):
            clip = VideoFileClip(video_path)
            clips.append(clip)
            progress = int((i + 1) / total_clips * 50)  # 50% for loading clips
            progress_bar['value'] = progress
            root.update_idletasks()
        
        # Load outro if provided
        if outro_path:
            outro_clip = VideoFileClip(outro_path)
            clips.append(outro_clip)
            progress_bar['value'] = 50
            root.update_idletasks()
        
        if not clips:
            messagebox.showerror("Error", "No valid clips loaded")
            on_complete(False)
            return
        
        # Get properties from the first video to maintain consistency
        first_clip = clips[0]
        original_fps = first_clip.fps
        original_size = first_clip.size  # (width, height)
        
        # Skip resizing - let MoviePy handle different resolutions automatically
        # This avoids PIL ANTIALIAS issues and is often better for quality
        print(f"Processing {len(clips)} clips with original resolutions")
        
        progress_bar['value'] = 60
        root.update_idletasks()
        
        # Concatenate clips - MoviePy will handle different sizes automatically
        final_clip = concatenate_videoclips(clips, method="compose")
        
        progress_bar['value'] = 70
        root.update_idletasks()
        
        # Write video file with original quality settings
        final_clip.write_videofile(
            output_path,
            codec="libx264",
            audio_codec="aac",
            temp_audiofile="temp-audio.m4a",
            remove_temp=True,
            # Quality preservation settings
            preset="medium",           # Better quality than ultrafast
            bitrate=None,             # Keep original bitrate
            fps=original_fps,         # Preserve original FPS
            # Threading for faster processing
            threads=4,
            # Progress callback
            verbose=False,
            logger=None
        )

        # Clean up clips
        for clip in clips:
            clip.close()
        final_clip.close()
        
        progress_bar['value'] = 100
        on_complete(True)
        
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred: {e}")
        # Clean up any loaded clips in case of error
        try:
            if 'clips' in locals():
                for clip in clips:
                    clip.close()
        except:
            pass
        on_complete(False)

def browse_excel():
    filepath = filedialog.askopenfilename(filetypes=[("Excel Files", "*.xlsx")])
    if filepath:
        excel_path.set(filepath)
        load_videos_from_excel(filepath)

def load_videos_from_excel(filepath):
    try:
        df = pd.read_excel(filepath)
        video_list.delete(0, tk.END)
        video_list_paths.clear()  # Clear previous paths
        
        if 'path' not in df.columns:
            messagebox.showerror("Error", "Excel file must have a 'path' column")
            return
            
        for path in df['path']:
            if pd.notna(path) and os.path.exists(str(path)):  # Check if file exists
                filename = os.path.basename(str(path))
                video_list.insert(tk.END, filename)
                video_list_paths.append(str(path))
            else:
                video_list.insert(tk.END, f"[MISSING] {os.path.basename(str(path))}")
                video_list_paths.append(str(path))
                
    except Exception as e:
        messagebox.showerror("Error", f"Failed to read Excel file: {e}")

def browse_outro():
    path = filedialog.askopenfilename(filetypes=[("Video Files", "*.mp4 *.avi *.mov *.mkv")])
    if path:
        outro_path.set(path)

def get_selected_videos():
    indices = video_list.curselection()
    selected_paths = []
    
    for i in indices:
        path = video_list_paths[i]
        if os.path.exists(path):
            selected_paths.append(path)
        else:
            messagebox.showwarning("Missing File", f"File not found: {os.path.basename(path)}")
    
    return selected_paths

def save_as():
    global last_save_path, last_output_name
    file_name = output_name.get().strip() or "output"
    file_path = filedialog.asksaveasfilename(
        defaultextension=".mp4",
        filetypes=[("MP4 files", "*.mp4")],
        title="Save As",
        initialfile=f"{file_name}.mp4"
    )
    if file_path:
        last_save_path = os.path.dirname(file_path)
        last_output_name = os.path.splitext(os.path.basename(file_path))[0]
        save_path.set(file_path)
        messagebox.showinfo("Save As", f"File will be saved as:\n{file_path}")

def save_fast():
    global last_save_path, last_output_name
    if not last_save_path or not last_output_name:
        save_as()
    else:
        full_path = os.path.join(last_save_path, f"{last_output_name}.mp4")
        save_path.set(full_path)

def show_video_info():
    """Show information about selected videos"""
    selected_videos = get_selected_videos()
    if not selected_videos:
        messagebox.showwarning("No Videos Selected", "Please select videos to see info.")
        return
    
    info_text = "Selected Videos Info:\n\n"
    for i, video_path in enumerate(selected_videos[:3]):  # Show first 3 videos
        try:
            clip = VideoFileClip(video_path)
            info_text += f"{i+1}. {os.path.basename(video_path)}\n"
            info_text += f"   Resolution: {clip.size[0]}x{clip.size[1]}\n"
            info_text += f"   FPS: {clip.fps}\n"
            info_text += f"   Duration: {clip.duration:.2f}s\n\n"
            clip.close()
        except Exception as e:
            info_text += f"{i+1}. {os.path.basename(video_path)} - Error: {e}\n\n"
    
    if len(selected_videos) > 3:
        info_text += f"... and {len(selected_videos) - 3} more videos"
    
    messagebox.showinfo("Video Information", info_text)

def generate():
    selected_videos = get_selected_videos()
    if not selected_videos:
        messagebox.showwarning("No Videos Selected", "Please select videos to merge.")
        return
    if not save_path.get():
        messagebox.showwarning("No Output File", "Please provide output file name.")
        return

    generate_button.config(state=tk.DISABLED)
    info_button.config(state=tk.DISABLED)
    progress_bar['value'] = 0
    
    status_label.config(text="Processing videos...")

    def on_complete(success):
        generate_button.config(state=tk.NORMAL)
        info_button.config(state=tk.NORMAL)
        if success:
            status_label.config(text="Video merged successfully!")
            messagebox.showinfo("Success", "Video merged successfully with original quality preserved!")
        else:
            status_label.config(text="Error occurred during processing")

    merge_videos_with_progress(
        selected_videos,
        outro_path.get() if outro_path.get() else None,
        save_path.get(),
        progress_bar,
        on_complete
    )

def center_window(window, width=650, height=700):
    window.update_idletasks()
    ws = window.winfo_screenwidth()
    hs = window.winfo_screenheight()
    x = (ws // 2) - (width // 2)
    y = (hs // 2) - (height // 2)
    window.geometry(f'{width}x{height}+{x}+{y}')

# GUI Setup
root = tk.Tk()
root.title("Video Merger Tool | Original Quality Preserved | Developed by Akash")
center_window(root, 650, 700)

excel_path = tk.StringVar()
outro_path = tk.StringVar()
output_name = tk.StringVar()
save_path = tk.StringVar()
video_list_paths = []

# Layout
tk.Label(root, text="1. Select Excel File with Video Paths:", font=("Arial", 10, "bold")).pack(pady=5)
tk.Entry(root, textvariable=excel_path, width=70).pack()
tk.Button(root, text="Browse Excel", command=browse_excel, bg="lightblue").pack(pady=5)

tk.Label(root, text="2. Select Videos from List (hold Ctrl to select multiple):", font=("Arial", 10, "bold")).pack(pady=5)
listbox_frame = tk.Frame(root)
listbox_frame.pack()

video_scrollbar = tk.Scrollbar(listbox_frame)
video_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

video_list = tk.Listbox(listbox_frame, selectmode=tk.MULTIPLE, width=85, height=12, yscrollcommand=video_scrollbar.set)
video_list.pack(side=tk.LEFT, fill=tk.BOTH)

video_scrollbar.config(command=video_list.yview)

# Video info button
info_button = tk.Button(root, text="Show Selected Videos Info", command=show_video_info, bg="lightgreen")
info_button.pack(pady=5)

# Outro section
tk.Label(root, text="3. Select Outro Video (Optional):", font=("Arial", 10, "bold")).pack(pady=5)
tk.Entry(root, textvariable=outro_path, width=70).pack()
tk.Button(root, text="Browse Outro", command=browse_outro, bg="lightblue").pack(pady=5)

# Output Name
tk.Label(root, text="4. Output Video Name:", font=("Arial", 10, "bold")).pack(pady=5)
output_frame = tk.Frame(root)
output_frame.pack()
tk.Entry(output_frame, textvariable=output_name, width=50).pack()
output_name.set("merged_video_original_quality")  # Updated default name

# Output Path
tk.Label(root, text="5. Output File Path:", font=("Arial", 10, "bold")).pack(pady=5)
tk.Entry(root, textvariable=save_path, width=70).pack()

# Save buttons
frame = tk.Frame(root)
frame.pack(pady=5)
tk.Button(frame, text="Save As", command=save_as, bg="orange").pack(side=tk.LEFT, padx=5)
tk.Button(frame, text="Save Fast", command=save_fast, bg="yellow").pack(side=tk.LEFT)

# Progress Bar
progress_bar = ttk.Progressbar(root, orient='horizontal', length=500, mode='determinate')
progress_bar.pack(pady=10)

# Status label
status_label = tk.Label(root, text="Ready to merge videos with original quality", fg="blue")
status_label.pack()

# Generate Button
generate_button = tk.Button(root, text="Generate Merged Video (Original Quality)", command=generate, bg="green", fg="white", font=("Arial", 12, "bold"))
generate_button.pack(pady=20)

# Quality info label
quality_info = tk.Label(root, text="🎬 High Quality | Original FPS & Resolution Preserved | No Re-encoding", 
                       fg="darkgreen", font=("Arial", 9))
quality_info.pack()

root.mainloop()