import os
from flask import Flask, request, render_template, send_file
from PIL import Image
from fpdf import FPDF
import uuid
# Import the new library for advanced matching
import imagehash 

# --- Configuration ---
app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
PHOTO_REPOSITORY = 'photo_folder'
PDF_OUTPUT_FILE = 'matched_photos.pdf'
HASH_THRESHOLD = 8 # Maximum Hamming distance for a match (adjust this value)

# Ensure the necessary folders exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PHOTO_REPOSITORY, exist_ok=True)

# --- ADVANCED Matching Logic (pHash) ---
def find_matches(uploaded_filepath):
    """
    Finds matches by comparing the Perceptual Hash (pHash) of the uploaded image 
    with all repository images.
    """
    match_files = []
    
    try:
        # 1. Calculate pHash for the uploaded image
        uploaded_img = Image.open(uploaded_filepath)
        uploaded_hash = imagehash.phash(uploaded_img)
        
        # 2. Iterate and compare with repository images
        for filename in os.listdir(PHOTO_REPOSITORY):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                repo_filepath = os.path.join(PHOTO_REPOSITORY, filename)
                try:
                    repo_img = Image.open(repo_filepath)
                    repo_hash = imagehash.phash(repo_img)
                    
                    # 3. Compare hashes using Hamming Distance
                    hash_distance = uploaded_hash - repo_hash
                    
                    if hash_distance <= HASH_THRESHOLD:
                        match_files.append(repo_filepath)
                        
                except Exception as e:
                    # Catch errors for corrupted or unreadable images in the repository
                    print(f"Error processing {filename} in repository: {e}")

        return match_files
        
    except Exception as e:
        # Catch errors if the uploaded file itself is invalid
        print(f"Error opening or hashing uploaded file: {e}")
        return []

# --- PDF Generation ---
def create_pdf_from_matches(uploaded_filepath, matched_files, output_path):
    """Generates a PDF containing the uploaded photo and all matched photos."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # 1. Add Uploaded Photo
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Uploaded Photo:", 0, 1)
    
    # Use PIL to ensure image is valid before adding to PDF
    try:
        img = Image.open(uploaded_filepath)
        # Save a temporary copy to ensure it's in a PDF-compatible format (e.g., JPEG)
        temp_path = os.path.join(UPLOAD_FOLDER, 'temp_' + str(uuid.uuid4()) + '.jpg')
        img.save(temp_path, 'JPEG')
        
        # Add the image to the PDF (width=100 units)
        pdf.image(temp_path, x=None, y=None, w=100)
        os.remove(temp_path) # Clean up temporary file
    except Exception as e:
        pdf.cell(0, 10, f"Error displaying uploaded photo: {e}", 0, 1)


    # 2. Add Matched Photos
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, f"Matched Photos ({len(matched_files)} found):", 0, 1)

    for match_filepath in matched_files:
        pdf.set_font("Arial", "", 12)
        pdf.cell(0, 10, f"File: {os.path.basename(match_filepath)}", 0, 1)
        
        try:
            # Similar logic: convert to a compatible format and add
            img = Image.open(match_filepath)
            temp_path = os.path.join(UPLOAD_FOLDER, 'temp_' + str(uuid.uuid4()) + '.jpg')
            img.save(temp_path, 'JPEG')
            
            pdf.image(temp_path, x=None, y=None, w=70)
            os.remove(temp_path)
        except Exception as e:
            pdf.cell(0, 10, f"Error displaying photo: {e}", 0, 1)

    pdf.output(output_path)


# --- Flask Routes ---
@app.route('/', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        
        # 1. Check for file part
        if 'file' not in request.files:
            return render_template('index.html', message='No file part.')
        
        file = request.files['file']
        
        # 2. Check for empty file name
        if file.filename == '':
            return render_template('index.html', message='No selected file.')
        
        # 3. Process the file only if it exists
        if file:
            # Securely save the uploaded file
            filename = str(uuid.uuid4()) + os.path.splitext(file.filename)[1]
            uploaded_filepath = os.path.join(UPLOAD_FOLDER, filename)
            file.save(uploaded_filepath)
            
            # 1. Match the photo
            matched_files = find_matches(uploaded_filepath)
            
            # 2. Generate the PDF (pdf_filepath is defined here)
            pdf_filepath = os.path.join(UPLOAD_FOLDER, PDF_OUTPUT_FILE)
            create_pdf_from_matches(uploaded_filepath, matched_files, pdf_filepath)
            
            # Clean up the original uploaded file (optional, but good practice)
            os.remove(uploaded_filepath)

            # 3. Send the PDF back to the user 
            # This is now safely inside the block where pdf_filepath was defined.
            return send_file(pdf_filepath, as_attachment=True, download_name=PDF_OUTPUT_FILE)
            
    # This handles the initial GET request to load the page
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)