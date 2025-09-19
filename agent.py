import os
from dotenv import load_dotenv
from textblob import TextBlob
import PyPDF2
import google.generativeai as genai
import tkinter as tk
from tkinter import filedialog, scrolledtext
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# -----------------------
# 1. Setup API Key
# -----------------------
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# -----------------------
# 2. Extract text from PDF
# -----------------------
def extract_text_from_pdf(pdf_path):
    text = ""
    with open(pdf_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text

# -----------------------
# 3. Summarize with Gemini
# -----------------------
def summarize_text(text):
    model = genai.GenerativeModel("gemini-2.5-flash-preview-05-20")
    prompt = f"""
    You are an ESG analysis assistant. Summarize the following text
    focusing only on Environmental, Social, and Governance aspects. Keep in mind that I 
    want a summary in such a manner that I can do text analytics using Text Blob pyhton
    I want the names of Important members written with their designation in bullets responsible 
    for ESG and all if there is not then skip it
    Keep sentences clear and non-confusing.

    Text:
    {text[:8000]}
    """
    response = model.generate_content(prompt)
    return response.text

# -----------------------
# 4. Analyze ESG Scores & Separate Text
# -----------------------
def analyze_esg(summary):
    categories = {
        "Environmental": ["climate", "carbon", "sustainability", "pollution", "energy", "water", "waste", "renewable", "emissions", "biodiversity", "packaging", "resilience"],
        "Social": ["community", "employees", "diversity", "safety", "training", "wellbeing", "pay", "inclusion", "CSR", "health", "employee"],
        "Governance": ["board", "audit", "compliance", "ethics", "transparency", "policy", "cybersecurity", "executive", "whistleblowing", "shareholder", "reporting"]
    }

    scores = {"Environmental": 0, "Social": 0, "Governance": 0}
    esg_text = {"Environmental": "", "Social": "", "Governance": ""}

    blob = TextBlob(summary)
    sentiment = blob.sentiment.polarity

    summary_words = summary.lower().split()
    for category, keywords in categories.items():
        filtered_words = [word for word in summary_words if word in keywords]
        esg_text[category] = " ".join(filtered_words)
        # Simple scoring
        scores[category] = len(filtered_words) * (1 + sentiment)

    return scores, esg_text

# -----------------------
# 5. Generate WordCloud for given text and embed in Tkinter
# -----------------------
def generate_wordcloud(text, frame, title):
    wordcloud = WordCloud(width=400, height=300, background_color="white").generate(text)
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.imshow(wordcloud, interpolation="bilinear")
    ax.axis("off")
    ax.set_title(title, fontsize=12)

    canvas = FigureCanvasTkAgg(fig, master=frame)
    canvas.draw()
    canvas.get_tk_widget().pack(side=tk.LEFT, padx=10)

# -----------------------
# 6. Run Analysis Button Function
# -----------------------
def run_analysis():
    file_path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
    if not file_path:
        return

    raw_text = extract_text_from_pdf(file_path)
    summary = summarize_text(raw_text)
    scores, esg_texts = analyze_esg(summary)

    # Clear previous results
    output_text.delete(1.0, tk.END)
    for widget in wordcloud_frame.winfo_children():
        widget.destroy()

    # Display summary and scores
    output_text.insert(tk.END, "--- ESG Scores ---\n")
    for k, v in scores.items():
        output_text.insert(tk.END, f"{k}: {round(v,2)}\n")
    output_text.insert(tk.END, "--- ESG Summary ---\n\n")
    output_text.insert(tk.END, summary + "\n\n")
    # output_text.insert(tk.END, "--- ESG Scores ---\n")
    # for k, v in scores.items():
    #     output_text.insert(tk.END, f"{k}: {round(v,2)}\n")

    # Generate Word Clouds for E, S, G
    for category in ["Environmental", "Social", "Governance"]:
        generate_wordcloud(esg_texts[category], wordcloud_frame, category)

# -----------------------
# 7. Tkinter UI
# -----------------------
root = tk.Tk()
root.title("ESG Analyzer")
root.geometry("1200x700")

btn_upload = tk.Button(root, text="Upload PDF & Analyze", command=run_analysis, bg="green", fg="white", font=("Arial", 12))
btn_upload.pack(pady=10)

output_text = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=100, height=20)
output_text.pack(pady=10)

wordcloud_frame = tk.Frame(root)
wordcloud_frame.pack(pady=10)

root.mainloop()
