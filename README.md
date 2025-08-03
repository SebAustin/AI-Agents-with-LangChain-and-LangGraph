# AI-Powered Patient Education System

An interactive AI-powered health education system that helps users learn about medical topics through personalized summaries, comprehension quizzes, and reliable medical information retrieval.

## 🎯 Purpose

This system is designed to provide accessible, patient-friendly health education by:
- Searching for reliable medical information from trusted sources
- Creating easy-to-understand summaries of complex medical topics
- Testing comprehension through interactive quizzes
- Providing detailed feedback and educational reinforcement
- Maintaining privacy by clearing session data between topics

## ✨ Features

- **Intelligent Health Topic Search**: Uses Tavily search to find reliable medical information from trusted sources like Mayo Clinic, WebMD, Healthline, NIH, CDC, WHO, and MedlinePlus
- **Patient-Friendly Summaries**: Converts complex medical information into clear, accessible language
- **Interactive Comprehension Quizzes**: Tests understanding with multiple-choice questions
- **Detailed Feedback**: Provides explanations and citations for quiz answers
- **Privacy-Focused**: Clears session data between topics for user privacy
- **Multi-Session Support**: Allows users to learn about multiple health topics in one session

## 🏗️ Architecture

The system is built using:
- **LangChain**: For AI model integration and workflow management
- **LangGraph**: For creating complex, stateful conversational workflows
- **OpenAI GPT**: For generating summaries and quiz questions
- **Tavily Search**: For retrieving reliable medical information
- **Python**: Core programming language

## 📋 Prerequisites

Before installing and running this system, you'll need:

1. **Python 3.8+** installed on your system
2. **Jupyter Notebook** or **JupyterLab** for running the interactive notebook
3. **API Keys** for the following services:
   - OpenAI API key (for GPT model access)
   - Tavily API key (for web search functionality)

## 🚀 Installation

### 1. Clone or Download the Project

```bash
git clone <repository-url>
cd AI-Agents-with-LangChain-and-LangGraph
```

### 2. Install Required Dependencies

The system will automatically install the required packages when you run the notebook. The dependencies include:

- `langchain==0.2.16`
- `langchain_openai==0.1.23`
- `langgraph==0.2.19`
- `langchainhub==0.1.21`
- `tavily-python==0.4.0`
- `langchain-community==0.2.16`
- `python-dotenv==1.0.1`

### 3. Set Up Environment Variables

1. Create a `config.env` file in the project root directory
2. Add your API keys to the file:

```env
OPENAI_API_KEY="your-openai-api-key-here"
TAVILY_API_KEY="your-tavily-api-key-here"
```

**Important**: Replace the placeholder values with your actual API keys.

### 4. Get API Keys

#### OpenAI API Key
1. Visit [OpenAI's website](https://platform.openai.com/)
2. Create an account or sign in
3. Navigate to the API section
4. Generate a new API key
5. Copy the key and add it to your `config.env` file

#### Tavily API Key
1. Visit [Tavily's website](https://tavily.com/)
2. Create an account
3. Generate an API key
4. Copy the key and add it to your `config.env` file

## 🎮 Usage

### Running the System

1. **Start Jupyter Notebook**:
   ```bash
   jupyter notebook
   ```

2. **Open the Notebook**:
   - Navigate to `AI-Powered Patient Education System.ipynb`
   - Open the notebook in your browser

3. **Run the Cells**:
   - Execute all cells in order from top to bottom
   - The system will automatically install dependencies and set up the workflow
   - Follow the interactive prompts to start learning about health topics

### Interactive Workflow

The system follows this interactive workflow:

1. **Topic Selection**: Enter any health topic or medical condition you want to learn about
2. **Information Search**: The system searches for reliable medical information from trusted sources
3. **Summary Generation**: A patient-friendly summary is created in simple language
4. **Comprehension Check**: An interactive quiz tests your understanding
5. **Detailed Feedback**: Receive explanations and educational reinforcement
6. **Continue or End**: Choose to learn about another topic or end the session

### Example Usage

```
Welcome to HealthBot! I'm here to help you learn about health topics.
==================================================

What health topic or medical condition would you like to learn about?: diabetes

==================================================
Searching for reliable medical information about 'diabetes'...
==================================================

==================================================
Creating a patient-friendly summary of the medical information...
==================================================

==================================================
Here's what I found about your health topic:
==================================================

[Patient-friendly summary about diabetes appears here]

Have you finished reading? Type 'ready' when you're ready for a comprehension check: ready

==================================================
Time for your comprehension check!
==================================================

Question: What is the main difference between Type 1 and Type 2 diabetes?
A) Type 1 is more common than Type 2
B) Type 1 occurs when the body doesn't produce insulin, while Type 2 occurs when the body doesn't use insulin properly
C) Type 2 is always more severe than Type 1
D) There is no difference between the two types

Please enter your answer (A, B, C, or D): B

==================================================
Here's your quiz result:
==================================================

Grade: Correct
Explanation: Your answer is correct! Type 1 diabetes occurs when the body's immune system attacks and destroys the insulin-producing cells in the pancreas, so the body doesn't produce insulin. Type 2 diabetes occurs when the body becomes resistant to insulin or doesn't produce enough insulin to maintain normal blood sugar levels.

Would you like to learn about a new health topic? (yes/no): no

==================================================
Thank you for using HealthBot! Stay healthy and keep learning!
==================================================
```

## 🔧 Configuration

### Environment Variables

The system uses the following environment variables (configured in `config.env`):

- `OPENAI_API_KEY`: Your OpenAI API key for GPT model access
- `TAVILY_API_KEY`: Your Tavily API key for web search functionality

### Search Configuration

The system is configured to search trusted medical sources including:
- Mayo Clinic (mayoclinic.org)
- WebMD (webmd.com)
- Healthline (healthline.com)
- National Institutes of Health (nih.gov)
- Centers for Disease Control (cdc.gov)
- World Health Organization (who.int)
- MedlinePlus (medlineplus.gov)

## 🛠️ Troubleshooting

### Common Issues

1. **API Key Errors**:
   - Ensure your API keys are correctly set in `config.env`
   - Verify that your API keys are valid and have sufficient credits
   - Check that the keys are properly formatted without extra spaces

2. **Installation Issues**:
   - Make sure you're using Python 3.8 or higher
   - Try running `pip install --upgrade pip` before installing dependencies
   - If using a virtual environment, ensure it's activated

3. **Search Issues**:
   - If Tavily search fails, the system will fall back to using general medical knowledge
   - Check your internet connection
   - Verify your Tavily API key is valid

4. **Memory Issues**:
   - The system uses memory checkpoints to maintain conversation state
   - If you encounter memory issues, restart the kernel and run cells again

### Debug Mode

The notebook includes a debug cell that tests the Tavily search functionality. Run this cell first if you're experiencing search-related issues.

## 🔒 Privacy and Security

- **Session Privacy**: The system clears all conversation data between topics to maintain user privacy
- **No Data Storage**: No personal health information is stored permanently
- **Secure API Usage**: API keys are loaded from environment variables and not hardcoded

## 📚 Educational Value

This system is designed for:
- **Patients** seeking to understand their medical conditions
- **Students** learning about health topics
- **Healthcare professionals** looking for patient education tools
- **Anyone** interested in learning about health and medical topics

## 🤝 Contributing

To contribute to this project:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

## 🙏 Acknowledgments

- **LangChain** team for the powerful AI framework
- **OpenAI** for providing the GPT models
- **Tavily** for the reliable search API
- **Medical information sources** for providing accurate health content

## 📞 Support

If you encounter any issues or have questions:

1. Check the troubleshooting section above
2. Review the notebook comments for additional guidance
3. Ensure all dependencies are properly installed
4. Verify your API keys are valid and have sufficient credits

---

**Note**: This system is for educational purposes only and should not replace professional medical advice. Always consult with healthcare professionals for medical decisions. 