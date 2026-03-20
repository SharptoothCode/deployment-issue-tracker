# Deployment Issue Tracker

A simple tool for tracking issues during field deployments and commissioning.

Instead of scribbling on paper, texting yourself, or keeping a messy spreadsheet,
you log issues here. Mark them fixed. Mark them verified. Move on.

dynamarkmedia.com

---

## Getting Started (Windows)

### Step 1: Install Python (skip if you already have it)

1. Go to https://www.python.org/downloads/
2. Click the big yellow "Download Python" button
3. Run the installer
4. **IMPORTANT: Check the box that says "Add Python to PATH" at the bottom of the first screen**
5. Click "Install Now"

If you're not sure whether Python is installed, open a Command Prompt
(search "cmd" in the Start menu) and type:

    python --version

If you see a version number (3.9 or higher), you're good.

Alternatively, you can install Python from the Microsoft Store:
search "Python" and install Python 3.12 or newer.

### Step 2: Run the tracker

Double-click `run.bat`. That's it.

If Python is installed correctly, the app opens. If not, the batch file
will tell you what to do.

---

## How to Use

- Type an issue in the text box at the top and press Enter (or click Add)
- Click the F/C/star columns to toggle Fixed, Checked, and Bookmark flags
- Double-click a description or notes field to edit it
- Use the filters at the bottom to show only what you care about
- File > Save to save your work (or it saves to the default file automatically)

### Quick entry with notes

Use a semicolon to add description and notes in one shot:

    Display not powering on; might be CEC related

Or wrap the description in quotes if it contains a semicolon:

    "Audio cuts out; intermittent"; check DSP routing

---

## What the Columns Mean

| Column | What It Means |
|--------|--------------|
| F (Fixed) | A fix has been applied (code change, config change, hardware swap) |
| C (Checked) | The fix has been verified working in the real world |
| Star | Bookmarked for attention, punch list, or follow-up |

A typical workflow: log the issue, apply a fix (mark F), verify it later
(mark C), and move on. Use the star for anything that needs special
attention or should go on a punch list.

---

## The File

Everything saves to a single `.issues` text file. It's a plain-text
markdown table -- you can open it in Notepad, email it to someone, or
put it in a shared folder.

A sample file (`deployment.issues`) is included with example issues so you
can see how it works. Open the app and it loads automatically.

To start fresh, use File > Save As and pick a new filename. Or just
delete the contents of the sample file.

---

## Filters

| Filter | Shows |
|--------|-------|
| All | Everything |
| Unaddressed | Issues with no flags set (not fixed, not checked) |
| Fixed Needs Check | Fixed but not yet verified |
| Checked | Verified fixed |
| Bookmarked | Starred items only |

---

## Tips

- The .issues file is portable. Copy it to a USB drive, email it, or
  drop it in Dropbox/OneDrive. It's just text.
- You can have multiple .issues files for different projects. Use
  File > Open to switch between them.
- The app uses no external libraries. Just Python and tkinter (which
  comes with Python).

---

## License

Free to use. Free to modify. Do whatever you want with it.
