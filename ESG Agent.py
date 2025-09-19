import os
import time
from textblob import TextBlob
import PyPDF2
import google.generativeai as genai
import tkinter as tk
from tkinter import filedialog, scrolledtext
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import traceback
from dotenv import load_dotenv

# -----------------------
# Load .env and API key
# -----------------------
load_dotenv(override=True)
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("❌ No GEMINI_API_KEY found in environment variables. "
                     "Please set it in a .env file or your system environment.")

# Configure Gemini once at startup
genai.configure(api_key=API_KEY)

# -----------------------
# Logging function for errors / status messages
# -----------------------
def log_status(message, color="black"):
    error_text.config(state=tk.NORMAL)
    error_text.insert(tk.END, message + "\n", color)
    error_text.tag_config(color, foreground=color)
    error_text.see(tk.END)
    error_text.config(state=tk.DISABLED)

# -----------------------
# 1. Extract text from PDF
# -----------------------
def extract_text_from_pdf(pdf_path):
    text = ""
    try:
        with open(pdf_path, "rb") as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                text += page.extract_text() + "\n"
    except Exception as e:
        log_status(f"Error reading PDF: {e}", "red")
    return text

# -----------------------
# 2. Summarize with Gemini
# -----------------------
def summarize_text(text):
    try:
        model = genai.GenerativeModel("gemini-2.5-flash-preview-05-20")
        prompt = f"""
        Generate a detailed, comprehensive 3000-word academic summary on Environmental, Social, and Governance (ESG) practices and principles. The response must be well-structured, coherent, and cover the following focus areas in depth:
 Write the name of the company in the beginning
Introduction

Define ESG clearly and explain its importance in corporate sustainability and responsible investing.

Provide historical background on the evolution of ESG.

Explain why ESG is relevant for companies, investors, regulators, and stakeholders.

Environmental (E)

Explain environmental factors in ESG, such as climate change, carbon emissions, renewable energy, natural resource management, biodiversity, waste management, and pollution control.

Discuss the concept of carbon footprint and net-zero targets.

Provide global case studies/examples of companies with strong environmental practices and those facing criticism.

Social (S)

Explain social factors, including labor rights, employee wellbeing, health and safety, diversity and inclusion, community engagement, and supply chain responsibility.

Discuss the role of corporate social responsibility (CSR) within ESG.

Include real-world examples of both successful and failed social practices in organizations.

Governance (G)

Explain governance factors: board structure, ethics, transparency, compliance, anti-corruption policies, executive compensation, whistleblowing, and shareholder rights.

Explore the role of cybersecurity, risk management, and internal controls in governance.

Provide examples of governance best practices and scandals (e.g., Enron, Volkswagen).

ESG Reporting Frameworks & Standards

Explain major ESG frameworks and standards in detail: GRI, SASB, TCFD, CDP, EU Taxonomy, and UN SDGs alignment.

Compare their methodologies, scope, and adoption across regions.

Discuss challenges companies face in reporting and ensuring transparency.

Impact of ESG

Analyze how ESG influences:

Financial performance (profitability, risk reduction, long-term resilience).

Investor decisions (ESG funds, green bonds, sustainable investing trends).

Corporate reputation and stakeholder trust.

Include empirical evidence or notable studies linking ESG performance with financial outcomes.

Emerging Trends, Innovations & Criticisms

Discuss new technologies and innovations in ESG (AI in sustainability reporting, carbon capture, green fintech, blockchain for supply chain transparency).

Highlight growing focus areas such as biodiversity, climate risk disclosure, and just transition.

Critically evaluate challenges and criticisms of ESG, including greenwashing, inconsistent metrics, and cost burdens.

Case Studies

Provide examples of major global companies across industries (tech, energy, finance, manufacturing) that implement ESG successfully.

Contrast with companies that failed to meet ESG expectations and faced backlash.

Conclusion

Summarize the ESG landscape globally.

Discuss its role in shaping the future of corporate responsibility, investment strategy, and regulatory compliance.

Highlight long-term benefits, risks, and unanswered challenges.

Writing Style Requirements:

Use a formal, academic tone suitable for a university assignment.

Structure content with clear headings and subheadings.

Provide enough depth, detail, and real-world examples so the text reaches ~3000 words.

Ensure the following keywords are naturally integrated throughout the text for later keyword analysis:
sustainability, carbon footprint, diversity, governance, stakeholders, compliance, transparency, ESG reporting, responsible investing, resilience, renewable energy.sis.

        Text:
        {text[:8000]}
        """
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        log_status(f"Error during Gemini summarization: {e}", "red")
        traceback.print_exc()
        return ""

# -----------------------
# 3. Analyze ESG & Filter Words for Word Cloud
# -----------------------
def analyze_esg(summary):
    categories = {
        "Environmental": ["climate", "carbon", "sustainability", "pollution", "energy", "water",
                          "waste", "renewable", "emissions", "biodiversity", "packaging", "resilience"],
        "Social": ["community", "employees", "diversity", "safety", "training", "wellbeing", "pay",
                   "inclusion", "CSR", "health", "employee"],
        "Governance": ["board", "audit", "compliance", "ethics", "transparency", "policy",
                       "cybersecurity", "executive", "whistleblowing", "shareholder", "reporting"]
    }

    scores = {"Environmental": 0, "Social": 0, "Governance": 0}
    esg_text = {"Environmental": "", "Social": "", "Governance": ""}

    blob = TextBlob(summary)
    sentiment = blob.sentiment.polarity

    summary_words = summary.lower().split()
    for category, keywords in categories.items():
        filtered_words = [word for word in summary_words if word in keywords]
        esg_text[category] = " ".join(filtered_words)

        # Raw score
        raw_score = len(filtered_words) * (1 + sentiment)
        max_score = len(keywords) * 2  # Max possible score with sentiment = +1
        scaled_score = (raw_score / max_score) * 10 if max_score else 0
        scores[category] = round(scaled_score, 2)  # Scale to 0-10

    return scores, esg_text

# -----------------------
# 4. Generate WordCloud
# -----------------------
def generate_wordcloud(text, frame, title):
    if not text.strip():
        return
    wordcloud = WordCloud(width=400, height=300, background_color="white").generate(text)
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.imshow(wordcloud, interpolation="bilinear")
    ax.axis("off")
    ax.set_title(title, fontsize=12)

    canvas = FigureCanvasTkAgg(fig, master=frame)
    canvas.draw()
    canvas.get_tk_widget().pack(side=tk.LEFT, padx=10)

# -----------------------
# 5. Run Analysis
# -----------------------
def run_analysis():
    file_path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
    if not file_path:
        return

    start_time = time.time()  # Start timer

    raw_text = extract_text_from_pdf(file_path)
    if not raw_text.strip():
        log_status("PDF has no readable text.", "red")
        return

    summary = summarize_text(raw_text)
    if not summary:
        return

    scores, esg_texts = analyze_esg(summary)

    # Clear previous results
    output_text.delete(1.0, tk.END)
    for widget in wordcloud_frame.winfo_children():
        widget.destroy()

    # Display summary & scores
    output_text.insert(tk.END, "--- ESG Scores ---\n")
    for k, v in scores.items():
        output_text.insert(tk.END, f"{k}: {round(v,2)}\n")
    output_text.insert(tk.END, "\n--- ESG Summary ---\n\n")
    output_text.insert(tk.END, summary + "\n\n")

    # Generate Word Clouds for E, S, G
    for category in ["Environmental", "Social", "Governance"]:
        generate_wordcloud(esg_texts[category], wordcloud_frame, category)

    # Display elapsed time
    end_time = time.time()
    elapsed = end_time - start_time
    timer_label.config(text=f"Time Taken: {elapsed:.2f} seconds")
    log_status(f"Analysis completed in {elapsed:.2f} seconds.", "green")

# -----------------------
# 6. Tkinter UI
# -----------------------
root = tk.Tk()
root.title("Trillium ESG Analyzer")
root.geometry("1450x750")  # wider for error panel

# Left Frame (Main)
left_frame = tk.Frame(root)
left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

# Upload PDF & Analyze Button
btn_upload = tk.Button(left_frame, text="Upload PDF & Analyze", command=run_analysis,
                       bg="green", fg="white", font=("Arial", 12))
btn_upload.pack(pady=10)

# Timer Label
timer_label = tk.Label(left_frame, text="Time Taken: 0.00 seconds",
                       font=("Arial", 12, "italic"), fg="blue")
timer_label.pack(pady=5)

# Output Text
output_text = scrolledtext.ScrolledText(left_frame, wrap=tk.WORD, width=80, height=25)
output_text.pack(pady=10)

# WordCloud Frame
wordcloud_frame = tk.Frame(left_frame)
wordcloud_frame.pack(pady=10)

# Right Frame (Error/Status Panel)
right_frame = tk.Frame(root)
right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=5, pady=5)
tk.Label(right_frame, text="Error / Status Log", font=("Arial", 12, "bold")).pack()
error_text = scrolledtext.ScrolledText(right_frame, wrap=tk.WORD, width=50,
                                       height=45, state=tk.DISABLED)
error_text.pack(pady=5)

root.mainloop()
