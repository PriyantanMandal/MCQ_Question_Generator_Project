
from flask import Flask, render_template, request, jsonify
import os
import random
import PyPDF2
import nltk
import spacy

from nltk.tokenize import word_tokenize, sent_tokenize
from nltk import pos_tag
from nltk.corpus import wordnet



# -------------------------------
# Flask App
# -------------------------------
app = Flask(__name__)

# -------------------------------
# Download NLTK Resources
# -------------------------------
nltk.download("punkt")
nltk.download("averaged_perceptron_tagger")
nltk.download("wordnet")
nltk.download("omw-1.4")

# -------------------------------
# Load SpaCy Model
# -------------------------------
nlp = spacy.load("en_core_web_sm")


# -------------------------------
# Extract text from PDF
# -------------------------------
def extract_text_from_pdf(pdf_path):
    text = ""

    with open(pdf_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                text += page_text + " "

    return text.strip()


# -------------------------------
# Extract nouns
# -------------------------------
def extract_nouns(text):

    words = word_tokenize(text)

    tagged_words = pos_tag(words)

    nouns = []

    for word, tag in tagged_words:

        if tag in ["NN", "NNS", "NNP", "NNPS"]:

            if len(word) > 2:
                nouns.append(word)

    return list(set(nouns))


# -------------------------------
# Get distractors using WordNet
# -------------------------------
def get_distractors(word):

    distractors = set()

    try:

        synsets = wordnet.synsets(word, pos=wordnet.NOUN)

        for syn in synsets:

            for lemma in syn.lemmas():

                distractor = lemma.name().replace("_", " ")

                if distractor.lower() != word.lower():
                    distractors.add(distractor)

                if len(distractors) >= 3:
                    break

            if len(distractors) >= 3:
                break

    except Exception as e:

        print("WordNet Error:", e)

    return list(distractors)


# -------------------------------
# Generate MCQs
# -------------------------------
def generate_mcqs(text, num_questions):

    sentences = sent_tokenize(text)

    nouns = extract_nouns(text)

    random.shuffle(sentences)
    random.shuffle(nouns)

    mcqs = []

    used_sentences = set()
    used_answers = set()

    for sentence in sentences:

        if len(mcqs) >= num_questions:
            break

        for noun in nouns:

            if noun in sentence:

                if sentence in used_sentences:
                    continue

                if noun in used_answers:
                    continue

                distractors = get_distractors(noun)

                if len(distractors) < 3:
                    continue

                options = [noun] + distractors[:3]

                random.shuffle(options)

                question = sentence.replace(noun, "________", 1)

                mcqs.append(
                    {
                        "question": question,
                        "options": options,
                        "answer": noun,
                    }
                )

                used_sentences.add(sentence)
                used_answers.add(noun)

                break

    return mcqs


# -------------------------------
# Home Page
# -------------------------------
@app.route("/")
def index():
    return render_template("index.html")


# -------------------------------
# Generate MCQs
# -------------------------------
@app.route("/generate", methods=["POST"])
def generate():

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    num_questions = int(request.form.get("num_questions", 5))

    upload_folder = "uploads"

    os.makedirs(upload_folder, exist_ok=True)

    filepath = os.path.join(upload_folder, file.filename)

    file.save(filepath)

    text = extract_text_from_pdf(filepath)

    mcqs = generate_mcqs(text, num_questions)

    return jsonify(mcqs)


# -------------------------------
# Run App
# -------------------------------
if __name__ == "__main__":

    os.makedirs("uploads", exist_ok=True)

    app.run(debug=True)