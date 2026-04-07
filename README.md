# AI Comic Generator

An AI-powered web application that automatically generates comic book stories and images from user input. This project is built using Python (Flask) for the backend and integrates with **Ollama** for story generation and **Easy Diffusion** for image generation.

## 🌟 Features

*   **Story Generation**: Generates compelling scenes and dialogues using local LLMs (via Ollama).
*   **Image Generation**: Creates dynamic anime-style illustrations for each scene using Stable Diffusion (via Easy Diffusion).
*   **Web Interface**: Easy-to-use user interface for entering prompts and viewing the generated comic.
*   **Local Processing**: By default, leverages local AI models, ensuring privacy and avoiding API costs.

## 🛠️ Prerequisites

Before you can run this project locally, ensure you have the following installed:

1.  **Python 3.8+**: Make sure Python and `pip` are installed on your system.
2.  **Ollama**: Used for text generation. 
    *   Download from [ollama.com](https://ollama.com/)
    *   Pull the required model (e.g., `mistral`): Run `ollama run mistral` in your terminal to download and test it.
3.  **Easy Diffusion**: Used for image generation.
    *   Download from [easydiffusion.github.io](https://easydiffusion.github.io/)
    *   Ensure it is running and accessible (by default at `http://localhost:9000`).

## 🚀 Installation & Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/yourusername/ai-comic-generator.git
    cd ai-comic-generator
    ```

2.  **Create a Virtual Environment (Optional but recommended):**
    ```bash
    python -m venv venv
    
    # On Windows:
    venv\Scripts\activate
    
    # On macOS/Linux:
    source venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure API Endpoints (If needed):**
    The app is configured to look for Ollama at `http://localhost:11434` and Easy Diffusion at `http://localhost:9000`. 
    If your setup is different, you can tweak the URLs in the `config.py` file.

## 🎮 How to Run

1.  **Start Easy Diffusion** in the background.
2.  **Start Ollama** (it typically runs as a background service once installed).
3.  **Run the Flask application:**
    ```bash
    python app.py
    ```
4.  Open your web browser and go to `http://localhost:5000` (or the port specified in your console).

## 📁 Project Structure

*   `app.py`: The entry point for the Flask application.
*   `web.py`: Contains the Flask routes and views.
*   `config.py`: Configuration settings and constants (URLs, Timeouts, Image Sizes).
*   `story_service.py`: Handles interactions with the language model to generate comic scripts.
*   `image_service.py`: Handles prompt construction and API requests to Easy Diffusion to generate panel art.
*   `ollama_client.py`: A wrapper client for making robust requests to Ollama.
*   `templates/`: HTML files for the web interface.

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Images

<img width="1909" height="805" alt="Story ScreenShot " src="https://github.com/user-attachments/assets/c8847681-e194-45c6-bafd-62e7389b73b9" />
Story paltform where you can tell the story 

<img width="1918" height="1025" alt="Comic2 " src="https://github.com/user-attachments/assets/ca477a42-b4a5-4025-9140-67435db40237" />
<img width="1916" height="805" alt="Comic1" src="https://github.com/user-attachments/assets/15038014-f9f2-4377-a987-aebbbfb620cb" />
Panel in which story is generated 


## This project requires both CPU and GPU resources to run the models on your system. Since the models are free and open source, you can choose an image generation model that best suits your hardware. If you have a powerful CPU and GPU, you can use more advanced models that utilize larger amounts of RAM to generate higher-quality images. 



