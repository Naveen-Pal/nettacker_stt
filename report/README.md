# CS202 Lab Report - LaTeX Structure

This directory contains a modular LaTeX structure for creating lab reports with multiple assignments.

## File Structure

- `report.tex` - Master LaTeX file (main document)
- `lab1_content.tex` - Content for Lab Assignment 1
- `lab_template.tex` - Template for future lab assignments
- `README.md` - This file

## How to Use

### 1. Compile the Report
```bash
cd report
pdflatex report.tex
```

### 2. Add New Lab Assignments

1. **Copy the template:**
   ```bash
   cp lab_template.tex lab2_content.tex
   ```

2. **Edit the content** in `lab2_content.tex` with your specific lab details

3. **Add to master file** by inserting this line in `report.tex`:
   ```latex
   % Import the lab assignment content
   \input{lab1_content}
   
   % Import Lab Assignment 2
   \input{lab2_content}
   ```

4. **Recompile:**
   ```bash
   pdflatex report.tex
   ```

### 3. Customization

- **Colors:** Modify the color definitions in `report.tex`
- **Styling:** Adjust the section formatting and box styles
- **Header/Footer:** Customize the fancyhdr settings

## Features

- ✅ Clean, professional front page
- ✅ Modular content structure
- ✅ Color-coded sections and code blocks
- ✅ Automatic table of contents
- ✅ Consistent formatting across all labs
- ✅ Easy to maintain and extend

## Dependencies

All packages used are standard LaTeX packages available in most distributions:
- `geometry`, `setspace`, `graphicx`
- `fancyhdr`, `amsmath`, `amssymb`
- `hyperref`, `xcolor`, `listings`
- `inputenc`

## Notes

- The master file handles all styling and structure
- Each lab assignment is self-contained in its own file
- Code blocks are automatically styled with syntax highlighting
- Hyperlinks are automatically colored and clickable in PDF

