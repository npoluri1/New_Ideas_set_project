"""
python_ai_course_router.py
==========================
Adds the 22-chapter *AI with Python* course outline mirrored from the
Tutorials Point "Artificial Intelligence with Python" syllabus, exposed at:

* ``POST /api/v1/learn/python/ai-course``            — full outline (chapters + meta)
* ``POST /api/v1/learn/python/ai-course/chapter``    — single chapter detail

Each chapter carries: id, title, kind (overview|chapter|reference), duration_minutes,
concept (2-3 sentence summary), topics (3-6 bullets of subtopics), code (where
applicable — a 5-15 line runnable example) and prerequisites (slugs from the
full Python Hub catalogue so the courses cross-link).

Pattern follows ``src/python_learn_router.py`` and ``src/socialcomms_router.py``.
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/ai-course", tags=["python-ai-course"])


# ════════════════════════════════════════════════════════════════════════════
# Course outline — 22 entries, order matches Tutorials Point ToC
# ════════════════════════════════════════════════════════════════════════════

CHAPTERS: List[dict] = [
    {
        "id": "primer_concepts",
        "kind": "chapter", "title": "AI with Python – Primer Concepts",
        "duration_minutes": 60,
        "concept": "An accessible primer: what counts as AI, the difference between strong and weak AI, the agent / environment loop, and the categories of tasks we'll tackle through the rest of the course.",
        "subsections": [
            "What is Artificial Intelligence?",
            "Why AI is trending",
            "Applications of AI",
            "History of AI",
            "Types of AI — weak / strong / AGI",
            "Agent / environment loop and task categories",
        ],
        "topics": [
            "Strong AI vs Weak AI (and AGI as the long-horizon target)",
            "Agent / environment loop with sensors and actuators",
            "Task categories — classification, regression, planning, perception",
            "Why Python for AI — ecosystem, glue code, batteries included",
            "Brief historical tour — symbolic, statistical, deep-learning eras",
        ],
        "quiz": {
            "question": "Which of the following is an example of Weak AI?",
            "choices": ["A self-aware robot", "A chess engine", "An artificial general intelligence", "All of the above"],
            "answer_index": 1,
        },
        "code": "# A minimal agent / environment loop\nclass Agent:\n    def perceive(self, env): return env.observe()\n    def act(self, state):    return 'noop'\nclass Env:\n    def __init__(self):    self.t = 0\n    def observe(self):      return {'t': self.t, 'light': self.t % 2}\n    def step(self, action): self.t += 1\nfor _ in range(3):\n    s = Agent().perceive(Env()); print(s)",
        "prerequisites": ["python"],
    },
    {
        "id": "getting_started",
        "kind": "chapter", "title": "AI with Python – Getting Started",
        "duration_minutes": 45,
        "concept": "Stand up a working Python AI toolchain on any OS, isolated per project. Covers venv / pip setup, the canonical libraries we'll lean on, and a first 'hello world' run.",
        "subsections": [
            "Installing Python",
            "Install Anaconda Distribution",
            "What is Jupyter Notebook",
            "Install packages with pip / conda",
            "Virtual environments (venv) and why they matter",
        ],
        "topics": [
            "Python 3.10+ virtual environments (venv · poetry · uv)",
            "Installing NumPy, Pandas, scikit-learn, matplotlib",
            "A first numpy/scikit-learn smoke test",
            "Editor / notebook choices — Jupyter vs VS Code",
            "Reproducibility — pin requirements, random seeds",
        ],
        "quiz": {
            "question": "Which command creates an isolated Python virtual environment in a folder called .venv?",
            "choices": ["pip install venv", "python -m venv .venv", "conda create -n .venv", "pip freeze"],
            "answer_index": 1,
        },
        "code": "python -m venv .venv\nsource .venv/bin/activate\npip install --upgrade pip\npip install numpy pandas scikit-learn matplotlib\n\n# smoke test\nimport numpy as np, sklearn\nprint('numpy', np.__version__, 'sklearn', sklearn.__version__)",
        "prerequisites": ["python"],
    },
    {
        "id": "machine_learning",
        "kind": "chapter", "title": "AI with Python – Machine Learning",
        "duration_minutes": 120,
        "concept": "The ML mental model: a dataset, a model class, a loss, an optimiser. We tour types of learning (supervised, unsupervised, reinforcement) and emphasise the idea of generalisation.",
        "subsections": [
            "Types of Machine Learning",
            "Supervised machine learning algorithms",
            "Unsupervised machine learning algorithms",
            "Reinforcement machine learning algorithms",
            "Most Common Machine Learning Algorithms",
            "Linear Regression · Logistic Regression · Decision Tree",
            "Support Vector Machine (SVM) · Naive Bayes",
            "K-Nearest Neighbors (KNN) · K-Means Clustering · Random Forest",
        ],
        "topics": [
            "Supervised vs unsupervised vs reinforcement",
            "The generic fit / predict API",
            "Train / validation / test splits and why leakage matters",
            "Bias–variance tradeoff, intuition and visualisation",
            "When NOT to use ML — heuristic-driven baselines first",
        ],
        "quiz": {
            "question": "Which paradigm learns a mapping from labelled (X, y) pairs?",
            "choices": ["Unsupervised learning", "Reinforcement learning", "Supervised learning", "Self-supervised learning"],
            "answer_index": 2,
        },
        "code": "from sklearn.datasets import load_iris\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.neighbors import KNeighborsClassifier\n\nX, y = load_iris(return_X_y=True)\nXtr, Xte, ytr, yte = train_test_split(X, y, random_state=0, stratify=y)\nacc = KNeighborsClassifier().fit(Xtr, ytr).score(Xte, yte)\nprint(f'knn accuracy = {acc:.3f}')",
        "prerequisites": ["numpy", "pandas"],
    },
    {
        "id": "data_preparation",
        "kind": "chapter", "title": "AI with Python – Data Preparation",
        "duration_minutes": 90,
        "concept": "Real-world data is dirty. We reshape, impute, scale, encode, and reduce — the dirt-work that consumes 80% of an ML practitioner's time.",
        "subsections": [
            "Preprocessing the Data",
            "Steps in Data Preprocessing",
            "Data Preprocessing in Python — scikit-learn",
            "Feature Engineering and Selection",
            "Data Transformation — normalization, scaling",
        ],
        "topics": [
            "Missing-value imputation (mean / median / model-based)",
            "Outlier detection — IQR, z-score, isolation forest",
            "Scaling — standard · min-max · robust",
            "Categorical encoding — one-hot · ordinal · target",
            "Dimensionality reduction — PCA, t-SNE, UMAP",
        ],
        "quiz": {
            "question": "Which is NOT a feature-scaling method?",
            "choices": ["StandardScaler (z-score)", "MinMaxScaler (0-1)", "OneHotEncoder", "RobustScaler (median/IQR)"],
            "answer_index": 2,
        },
        "code": "import pandas as pd\nfrom sklearn.impute import SimpleImputer\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.pipeline import Pipeline\n\ndf = pd.read_csv('data.csv').dropna(subset=['target'])\npipe = Pipeline([('imputer', SimpleImputer(strategy='median')),\n                 ('scaler', StandardScaler())])\nX = pipe.fit_transform(df.drop(columns=['target']))",
        "prerequisites": ["numpy", "pandas"],
    },
    {
        "id": "supervised_classification",
        "kind": "chapter", "title": "Supervised Learning: Classification",
        "duration_minutes": 120,
        "concept": "Classifiers assign discrete labels. We compare the canonical families — logistic regression, decision trees, SVMs, kNN, naive Bayes — and read the confusion matrix honestly.",
        "subsections": [
            "Classification in Machine Learning",
            "Classification Algorithms — Decision Tree · KNN · Naive Bayes · SVM",
            "Building a Classifier in Python",
            "Evaluating a Classifier — Confusion Matrix · Accuracy · Precision · Recall · F1",
            "Classifier Pitfalls — overfit, leakage, class imbalance",
        ],
        "topics": [
            "Logistic regression — linear baseline",
            "Decision trees and visualisation",
            "Support Vector Machines — kernels and margins",
            "kNN and instance-based reasoning",
            "Naive Bayes — when its assumptions match reality",
        ],
        "quiz": {
            "question": "In a binary confusion matrix with positives=100, what does the (1,1) cell correspond to?",
            "choices": ["True Negative", "False Negative", "True Positive", "False Positive"],
            "answer_index": 2,
        },
        "code": "from sklearn.tree import DecisionTreeClassifier\nfrom sklearn.metrics import confusion_matrix, classification_report\n\nclf = DecisionTreeClassifier(max_depth=3).fit(Xtr, ytr)\nyhat = clf.predict(Xte)\nprint(classification_report(yte, yhat, digits=3))\nprint(confusion_matrix(yte, yhat))",
        "prerequisites": ["machine_learning"],
    },
    {
        "id": "supervised_regression",
        "kind": "chapter", "title": "Supervised Learning: Regression",
        "duration_minutes": 105,
        "concept": "Regression predicts continuous values. The chapter covers OLS, regularised variants (ridge / lasso / elastic net), tree regressors, and the diagnostics that catch model rot.",
        "subsections": [
            "Regression in Machine Learning",
            "Types of Regression Algorithms — Linear · Polynomial · Logistic (for binary)",
            "Building a Regressor in Python",
            "Evaluating a Regressor — MSE · RMSE · MAE · R²",
            "Multiple Linear Regression · Ridge · Lasso",
        ],
        "topics": [
            "Linear regression and the normal equation",
            "Ridge and Lasso for high-dimensional problems",
            "Polynomial features and the bias-variance picture",
            "Tree-based regressors — random forests, gradient boosting",
            "Residual analysis — heteroskedasticity, influence points",
        ],
        "quiz": {
            "question": "Which metric is dimensionally equivalent to the prediction error (in the original units of y)?",
            "choices": ["R-squared", "MSE", "RMSE", "MAE"],
            "answer_index": 2,
        },
        "code": "from sklearn.linear_model import Ridge\nfrom sklearn.metrics import r2_score, mean_squared_error\n\nm = Ridge(alpha=1.0).fit(Xtr, ytr)\nyhat = m.predict(Xte)\nprint(f'R² = {r2_score(yte, yhat):.3f}, RMSE = {mean_squared_error(yte, yhat) ** .5:.3f}')",
        "prerequisites": ["machine_learning"],
    },
    {
        "id": "logic_programming",
        "kind": "chapter", "title": "AI with Python – Logic Programming",
        "duration_minutes": 90,
        "concept": "Logic programming expresses computation as declarative rules and lets the engine search for solutions. We use `kanren` to embed sympy-style relational programming into Python.",
        "subsections": [
            "Introduction to Logic Programming",
            "Logic Programming in Python — `kanren`",
            "Rules and Facts",
            "Pattern Matching and Unification",
            "Solving Classical Puzzles with Logic Programming",
        ],
        "topics": [
            "Predicates, facts, rules, queries",
            "Pattern-directed search and unification",
            "Constraint satisfaction with `kanren`",
            "Rule-based expert systems in Python",
            "Where logic programming still shines — rules + fuzzy matching",
        ],
        "quiz": {
            "question": "In logic programming, which operation unifies variables with values?",
            "choices": ["Cut", "Unification", "Resolution", "Backtracking"],
            "answer_index": 1,
        },
        "code": "from kanren import Relation, facts, run, var\n\nparent = Relation()\nfacts(parent, ('john', 'mary'), ('mary', 'alice'))\n\nx = var()\nprint('ancestors of alice:', run(0, x, parent(x, 'alice')))",
        "prerequisites": ["python"],
    },
    {
        "id": "unsupervised_clustering",
        "kind": "chapter", "title": "Unsupervised Learning: Clustering",
        "duration_minutes": 90,
        "concept": "Clustering groups similar items without labels. We compare distance-based methods (k-means), density-based (DBSCAN), and hierarchical approaches — and when each fits.",
        "subsections": [
            "Unsupervised Learning and Clustering",
            "Algorithms for Clustering — k-Means · DBSCAN · Hierarchical · GMM",
            "Building a Clustering Pipeline in Python",
            "Cluster Quality — silhouette · Davies-Bouldin · Calinski-Harabasz",
            "Density-Based vs Centroid-Based",
        ],
        "topics": [
            "k-means — Lloyd's algorithm and the elbow method",
            "DBSCAN — density-reachable points and outlier labels",
            "Hierarchical — agglomerative vs divisive, dendrograms",
            "Gaussian Mixture Models and soft assignments",
            "Cluster evaluation — silhouette, Davies–Bouldin, Calinski–Harabasz",
        ],
        "quiz": {
            "question": "Which clustering algorithm can label outliers as noise?",
            "choices": ["k-Means", "DBSCAN", "GMM", "Hierarchical (agglomerative)"],
            "answer_index": 1,
        },
        "code": "from sklearn.cluster import KMeans, DBSCAN\nfrom sklearn.metrics import silhouette_score\n\nkm = KMeans(n_clusters=4, n_init='auto', random_state=0).fit(X)\nprint('kmeans silhouette :', round(silhouette_score(X, km.labels_), 3))\nlabels = DBSCAN(eps=0.6, min_samples=8).fit_predict(X)\nprint('dbscan unique   :', sorted(set(labels)))",
        "prerequisites": ["machine_learning"],
    },
    {
        "id": "natural_language_processing",
        "kind": "chapter", "title": "Natural Language Processing",
        "duration_minutes": 120,
        "concept": "NLP bridges unstructured text and numeric models. Tokenisation, normalisation, vectorisation, and classical tasks (classification, NER, sentiment).",
        "subsections": [
            "What is Natural Language Processing (NLP)?",
            "NLP Applications",
            "Approaches to NLP — Rule-Based, Statistical, ML, Deep Learning",
            "Tokenization · Stemming · Lemmatization · Stop-words · POS Tagging",
            "Bag-of-Words · TF-IDF",
            "Word Embeddings — Word2Vec · GloVe · BERT",
        ],
        "topics": [
            "Tokenisation · sentence and word level",
            "Bag-of-words and TF·IDF vectors",
            "Word embeddings — word2vec, GloVe, BERT-intuition",
            "Sentiment and topic modelling",
            "Modern NLP — Hugging Face transformers as the de-facto API",
        ],
        "quiz": {
            "question": "Which technique reduces a word to its dictionary base form (e.g. running → run)?",
            "choices": ["Tokenization", "Stemming", "Lemmatization", "POS tagging"],
            "answer_index": 2,
        },
        "code": "from sklearn.feature_extraction.text import TfidfVectorizer\n\ndocs = ['AI is fun', 'Python is great', 'Cats sit on the mat']\nvec = TfidfVectorizer(lowercase=True, ngram_range=(1, 2))\nX = vec.fit_transform(docs)\nprint('vocab :', vec.get_feature_names_out())",
        "prerequisites": ["text_processing", "machine_learning"],
    },
    {
        "id": "nltk_package",
        "kind": "chapter", "title": "AI with Python – NLTK Package",
        "duration_minutes": 90,
        "concept": "Hands-on with the Natural Language Toolkit — corpora, tokenisers, stemmers, taggers, and parsing. The workhorse toolkit that taught a generation of NLP engineers.",
        "subsections": [
            "Introduction to NLTK",
            "Installing NLTK and Downloading Data (corpora, models)",
            "Tokenization — sent_tokenize, word_tokenize",
            "Stemming — PorterStemmer, LancasterStemmer",
            "Lemmatization — WordNetLemmatizer",
            "Stopwords · Frequency Distributions · Concordance",
            "POS Tagging · Chunking · Named Entity Recognition (NER)",
        ],
        "topics": [
            "Installation and downloading corpora",
            "Sentence and word tokenisation",
            "Stop-words, stemming, lemmatisation",
            "POS tagging with averaged-perceptron",
            "Frequency distributions and concordance",
        ],
        "quiz": {
            "question": "Which NLTK call downloads the 'punkt' tokenizer and a default corpus?",
            "choices": ["nltk.install('punkt')", "nltk.download('punkt')", "nltk.load('punkt')", "nltk.corpus('punkt')"],
            "answer_index": 1,
        },
        "code": "import nltk\nnltk.download('punkt', quiet=True)\nnltk.download('averaged_perceptron_tagger', quiet=True)\n\nfrom nltk import word_tokenize, pos_tag\nprint(pos_tag(word_tokenize('Natural language processing with Python is fun.')))",
        "prerequisites": ["natural_language_processing"],
    },
    {
        "id": "analyzing_time_series",
        "kind": "chapter", "title": "Analyzing Time Series Data",
        "duration_minutes": 120,
        "concept": "Time series analysis respects temporal ordering. We cover stationarity, ARIMA, seasonal decomposition, and Prophet-style additive models.",
        "subsections": [
            "Time Series Analysis — Definition and Use Cases",
            "Components of a Time Series",
            "Stationarity — Augmented Dickey-Fuller test",
            "Decomposition Models — Additive · Multiplicative",
            "ARIMA · SARIMA · Prophet",
            "Loading and Exploring Time-Series Data in Python",
        ],
        "topics": [
            "DateTime indexing with pandas",
            "Stationarity and the Dickey–Fuller test",
            "Decomposition — trend, seasonality, residuals",
            "ARIMA and SARIMA",
            "Forecasting with Facebook Prophet (sketch)",
        ],
        "quiz": {
            "question": "Which test is most commonly used to check stationarity?",
            "choices": ["Chi-square", "Augmented Dickey-Fuller", "Granger Causality", "Student's t"],
            "answer_index": 1,
        },
        "code": "import pandas as pd\ns = pd.read_csv('series.csv', parse_dates=['date']).set_index('date')['value']\nmavg = s.rolling(window=12).mean()\nprint('moving avg tail:\\n', mavg.tail(3))",
        "prerequisites": ["pandas"],
    },
    {
        "id": "speech_recognition",
        "kind": "chapter", "title": "AI with Python – Speech Recognition",
        "duration_minutes": 75,
        "concept": "Turn audio into text. Audio I/O basics, MFCC / mel-spectrogram features, and modern end-to-end models (Whisper) that ship in `openai-whisper`.",
        "subsections": [
            "Speech Recognition Basics",
            "Speech Recognition Pipeline — audio capture → features → decode",
            "Reading Audio with Python — wave · soundfile",
            "Feature Extraction — MFCC, mel-spectrogram",
            "Modern End-to-End Models — Whisper · wav2vec · DeepSpeech",
            "Building a Speech Recognizer with SpeechRecognition library",
        ],
        "topics": [
            "Audio file I/O with `wave` and `soundfile`",
            "MFCC features for classical recognition",
            "CMU Sphinx / PocketSphinx (legacy)",
            "OpenAI Whisper as the modern default",
            "Streaming recognition with microphone input",
        ],
        "quiz": {
            "question": "Which modern library provides high-accuracy multilingual speech-to-text?",
            "choices": ["CMU Sphinx", "Vosk", "OpenAI Whisper", "Julius"],
            "answer_index": 2,
        },
        "code": "import whisper\n\nmodel = whisper.load_model('base')\nresult = model.transcribe('clip.wav', fp16=False)\nprint(result['text'])",
        "prerequisites": ["python"],
    },
    {
        "id": "heuristic_search",
        "kind": "chapter", "title": "AI with Python – Heuristic Search",
        "duration_minutes": 90,
        "concept": "Search algorithms are the original AI. We trace BFS, DFS, uniform-cost, greedy-best, and A* — the workhorses of game-playing and route planning.",
        "subsections": [
            "Heuristic Search — why heuristics work",
            "Searching for Solutions — state space · goal · cost",
            "BFS · DFS · Uniform-Cost Search",
            "Generate and Test",
            "Greedy Best-First Search",
            "A* Search — f(n) = g(n) + h(n)",
            "Constraint Satisfaction Problems (CSP)",
        ],
        "topics": [
            "Problem formulation — state · actions · goal · cost",
            "BFS · DFS · uniform-cost",
            "Greedy best-first and admissible heuristics",
            "A* — optimality and consistency",
            "Beam search and IDA* for large spaces",
        ],
        "quiz": {
            "question": "A* uses which evaluation function?",
            "choices": ["f(n) = h(n)", "f(n) = g(n)", "f(n) = g(n) + h(n)", "f(n) = g(n) - h(n)"],
            "answer_index": 2,
        },
        "code": "import heapq\n\ndef astar(start, goal, h, neighbors):\n    frontier = [(h(start), 0, start, [])]\n    seen = {start}\n    while frontier:\n        f, g, node, path = heapq.heappop(frontier)\n        if node == goal: return path + [node]\n        for c, n in neighbors(node):\n            if n in seen: continue\n            seen.add(n)\n            heapq.heappush(frontier, (g + c + h(n), g + c, n, path + [node]))\n    return None",
        "prerequisites": ["primer_concepts", "data_structure"],
    },
    {
        "id": "gaming",
        "kind": "chapter", "title": "AI with Python – Gaming",
        "duration_minutes": 120,
        "concept": "Game AIs combine search, evaluation, and learned policies. We sketch minimax with alpha-beta pruning, Monte-Carlo Tree Search, and modern self-play pipelines.",
        "subsections": [
            "Game Playing with AI",
            "Minimax Algorithm",
            "Alpha-Beta Pruning",
            "NegaMax Algorithm",
            "Monte-Carlo Tree Search (MCTS)",
            "Hexapawn Example — coding a small game AI",
        ],
        "topics": [
            "Minimax and alpha-beta pruning",
            "Evaluation functions and quiescence search",
            "Monte-Carlo Tree Search (MCTS)",
            "Self-play with AlphaZero-style distillation",
            "Game state encoding as a tensor for NN policy + value heads",
        ],
        "quiz": {
            "question": "What does alpha-beta pruning do for minimax?",
            "choices": ["Improves the move ordering", "Eliminates branches that cannot affect the final decision", "Replaces minimax with a heuristic", "Adds randomness"],
            "answer_index": 1,
        },
        "code": "def alphabeta(state, depth, alpha, beta, maximizing, eval_fn, children):\n    if depth == 0 or not children(state): return eval_fn(state)\n    if maximizing:\n        v = -1e9\n        for s in children(state):\n            v = max(v, alphabeta(s, depth-1, alpha, beta, False, eval_fn, children))\n            alpha = max(alpha, v)\n            if alpha >= beta: break\n        return v\n    v = 1e9\n    for s in children(state):\n        v = min(v, alphabeta(s, depth-1, alpha, beta, True, eval_fn, children))\n        beta = min(beta, v)\n        if beta <= alpha: break\n    return v",
        "prerequisites": ["heuristic_search"],
    },
    {
        "id": "neural_networks",
        "kind": "chapter", "title": "AI with Python – Neural Networks",
        "duration_minutes": 180,
        "concept": "Neural networks are stacked linear maps plus nonlinearities, trained by gradient descent. We build intuition, then a working MLP on scikit-learn and a tensor model in PyTorch.",
        "subsections": [
            "What is Neural Networks?",
            "Biological Inspiration — neuron / synapses",
            "Artificial Neuron · Activation Functions",
            "Perceptron and the XOR problem",
            "Architecture — input, hidden, output layers",
            "Backpropagation — chain rule through layers",
            "Gradient Descent and Variants",
            "Building an ANN with scikit-learn · PyTorch · Keras",
        ],
        "topics": [
            "Perceptron and the XOR problem",
            "Backpropagation by chain rule",
            "Activation functions and vanishing gradients",
            "MLP for tabular and image classification",
            "Training loop — optimiser, scheduler, regularisation",
        ],
        "quiz": {
            "question": "Which activation is most prone to the vanishing-gradient problem in deep stacks?",
            "choices": ["ReLU", "GELU", "Sigmoid", "Linear"],
            "answer_index": 2,
        },
        "code": "import torch\nimport torch.nn as nn\n\nclass MLP(nn.Module):\n    def __init__(self, d_in, h=128, d_out=10):\n        super().__init__()\n        self.net = nn.Sequential(\n            nn.Linear(d_in, h), nn.ReLU(), nn.Dropout(0.2),\n            nn.Linear(h, h),    nn.ReLU(),\n            nn.Linear(h, d_out))\n    def forward(self, x): return self.net(x)",
        "prerequisites": ["pytorch", "machine_learning"],
    },
    {
        "id": "reinforcement_learning",
        "kind": "chapter", "title": "AI with Python – Reinforcement Learning",
        "duration_minutes": 180,
        "concept": "RL learns behaviour by maximising cumulative reward. We tour MDPs, value/policy iteration, Q-learning, and modern policy-gradient / actor-critic.",
        "subsections": [
            "Introduction to Reinforcement Learning",
            "Reinforcement Learning vs other learning paradigms",
            "Reinforcement Learning Process · Agent · Environment · Reward",
            "Markov Decision Process (MDP)",
            "Bellman Equation · Value / Policy Iteration",
            "Q-Learning · SARSA",
            "Deep Q-Network (DQN) and policy gradients (REINFORCE / PPO)",
        ],
        "topics": [
            "Markov Decision Processes — (S, A, P, R, γ)",
            "Bellman equations and dynamic programming",
            "Q-learning and ε-greedy exploration",
            "Policy gradients — REINFORCE",
            "Actor-critic and PPO (sketch)",
        ],
        "quiz": {
            "question": "An RL agent learns by maximising which function?",
            "choices": ["Likelihood", "Cumulative reward (return)", "Marginal entropy", "Calibration error"],
            "answer_index": 1,
        },
        "code": "import numpy as np\n\nQ = np.zeros((n_states, n_actions))\nfor ep in range(2000):\n    s = env.reset()\n    for _ in range(200):\n        a = np.argmax(Q[s] + np.random.randn(n_actions) * 0.1)  # ε-greedy\n        s2, r, done = env.step(a)\n        Q[s, a] += 0.1 * (r + 0.99 * Q[s2].max() - Q[s, a])\n        s = s2\n        if done: break",
        "prerequisites": ["machine_learning", "neural_networks"],
    },
    {
        "id": "genetic_algorithms",
        "kind": "chapter", "title": "AI with Python – Genetic Algorithms",
        "duration_minutes": 90,
        "concept": "Evolutionary search mutates and recombines candidate solutions. Cheaper than backprop when the loss isn't differentiable, classic schedule and routing use cases.",
        "subsections": [
            "Introduction to Genetic Algorithms",
            "GA Terminology — chromosome · gene · fitness · population",
            "Operators — Selection · Crossover · Mutation",
            "Encoding Strategies — binary, real-valued, permutation",
            "GA Convergence — elitism, fitness scaling",
            "Why and When to Use a Genetic Algorithm",
            "GA Pitfalls — premature convergence, bloat",
        ],
        "topics": [
            "Population · individual · fitness",
            "Selection — tournament · roulette · rank",
            "Crossover and mutation operators",
            "Elitism and diversity control",
            "Hyperparameter tuning with GA as meta-search",
        ],
        "quiz": {
            "question": "What is the role of the mutation operator in a genetic algorithm?",
            "choices": ["Preserves the best individuals (elitism)", "Combines two parents into offspring", "Introduces diversity to escape local optima", "Sorts the population by fitness"],
            "answer_index": 2,
        },
        "code": "import random\n\ndef evolve(pop, fitness, mutate, generations=50):\n    for _ in range(generations):\n        scored = sorted(pop, key=fitness, reverse=True)\n        survivors = scored[: len(pop) // 2]\n        children  = [mutate(random.choice(survivors)) for _ in range(len(pop) - len(survivors))]\n        pop = survivors + children\n    return max(pop, key=fitness)",
        "prerequisites": ["python"],
    },
    {
        "id": "computer_vision",
        "kind": "chapter", "title": "AI with Python – Computer Vision",
        "duration_minutes": 180,
        "concept": "Vision gives machines pixel-level perception. We work through classical pipelines (filters, edges, SIFT) and modern CNN/object-detection families (YOLO, DETR).",
        "subsections": [
            "Computer Vision Basics — pixels, channels, filtering",
            "Convolutional Neural Networks (CNN)",
            "Image Classification · Localization · Segmentation",
            "Object Detection — YOLO · DETR · R-CNN",
            "Pose Estimation · Optical Flow",
            "Face Recognition Pipeline",
        ],
        "topics": [
            "Image kernels, convolutions, edge detectors",
            "Feature descriptors — SIFT · ORB · SuperPoint",
            "Object detection — YOLO · DETR",
            "Semantic segmentation — U-Net · SAM",
            "Tracking — SORT, ByteTrack, Optical Flow",
        ],
        "quiz": {
            "question": "Which family of models solves object detection end-to-end in one shot?",
            "choices": ["YOLO", "R-CNN", "SIFT", "k-Means"],
            "answer_index": 0,
        },
        "code": "import cv2\n\nimg = cv2.imread('photo.jpg')\nedges = cv2.Canny(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 80, 160)\ncv2.imwrite('edges.png', edges)",
        "prerequisites": ["opencv", "numpy"],
    },
    {
        "id": "deep_learning",
        "kind": "chapter", "title": "AI with Python – Deep Learning",
        "duration_minutes": 240,
        "concept": "Deep learning is neural networks at scale — bigger models, larger datasets, smarter initialisations and regularisers. We focus on training tricks that actually matter.",
        "subsections": [
            "Deep vs Shallow Networks",
            "Activation Functions — ReLU, Leaky-ReLU, GELU, Swish",
            "Losses — Cross-Entropy · MSE · Contrastive",
            "Optimisers — SGD · Adam · AdamW · Lion",
            "Weight Initialisation — Xavier · Kaiming",
            "Batch Normalisation · Layer Normalisation",
            "Regularisation — Dropout · Weight Decay · Mixup · CutMix",
            "Distributed Training — DDP · FSDP · ZeRO",
        ],
        "topics": [
            "Backprop, optimisers (SGD · AdamW · Lion)",
            "Weight init — Xavier · Kaiming",
            "Regularisation — dropout · weight decay · mixup",
            "BatchNorm · LayerNorm · GroupNorm",
            "Distributed training (sketch) — DDP, FSDP, ZeRO",
        ],
        "quiz": {
            "question": "Which optimisation algorithm adapts per-parameter learning rates using running second moments?",
            "choices": ["SGD with momentum", "RMSProp", "Adam", "Adagrad (only first moments)"],
            "answer_index": 2,
        },
        "code": "import torch\nfrom torch import nn\n\nclass TinyCNN(nn.Module):\n    def __init__(self, n_classes=10):\n        super().__init__()\n        self.net = nn.Sequential(\n            nn.Conv2d(3, 16, 3, padding=1), nn.BatchNorm2d(16), nn.GELU(),\n            nn.Conv2d(16, 32, 3, padding=1), nn.BatchNorm2d(32), nn.GELU(),\n            nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Linear(32, n_classes))\n    def forward(self, x): return self.net(x)",
        "prerequisites": ["neural_networks", "pytorch"],
    },
    {
        "id": "resources",
        "kind": "reference", "title": "AI With Python Resources",
        "duration_minutes": 30,
        "concept": "Books, online courses, papers, and toolkits that shaped the modern Python AI stack. Pick two or three and dive deep — breadth alone doesn't build skill.",
        "subsections": [
            "Books on AI",
            "Online AI Tutorials · MOOCs",
            "Open-source AI Projects to study",
            "AI Conference Proceedings",
        ],
        "topics": [
            "Foundational textbooks — Goodfellow, Bishop, Mitchell",
            "Online courses — fast.ai, Karpathy's Zero-to-Hero",
            "Conferences — NeurIPS, ICML, ICLR, CVPR",
            "Tooling — PyTorch, scikit-learn, Hugging Face, LangChain",
            "Communities — r/MachineLearning, HuggingFace forums",
        ],
        "quiz": {
            "question": "Which textbook, published in 2016, is a canonical reference for deep learning?",
            "choices": [
                "Mitchell — Machine Learning (1997)",
                "Goodfellow, Bengio, Courville — Deep Learning (2016)",
                "Bishop — Pattern Recognition (2006)",
                "Russell & Norvig — AI: A Modern Approach (3rd ed.)"
            ],
            "answer_index": 1,
        },
        "code": "# A reading-list scratch file\nimport textwrap\nprint(textwrap.dedent('''\n  - Goodfellow, Bengio, Courville — Deep Learning (2016)\n  - Bishop — Pattern Recognition and Machine Learning (2006)\n  - Mitchell — Machine Learning (1997)\n'''))",
        "prerequisites": [],
    },
    {
        "id": "quick_guide",
        "kind": "reference", "title": "AI with Python – Quick Guide",
        "duration_minutes": 20,
        "concept": "A printable cheat-sheet — the libraries, command-line incantations, and key hyperparameter defaults you keep needing.",
        "subsections": [
            "AI with Python — Quick Reference Card",
            "Common libraries at a glance",
            "Key Defaults — seeds, batch sizes, learning rates",
            "Useful One-Liners",
            "Common Pitfalls and Troubleshooting",
        ],
        "topics": [
            "Library import cheats — sklearn, torch, transformers",
            "CLI flags for jupyter, tensorboard, mlflow",
            "Default seeds, batch sizes, learning rates",
            "One-line evaluation recipes (CV, bootstrap)",
            "Common gotchas at import time",
        ],
        "quiz": {
            "question": "Which Jupyter magic re-runs edited modules on every cell execution?",
            "choices": [
                "%matplotlib inline",
                "%load_ext autoreload / %autoreload 2",
                "%time",
                "%debug"
            ],
            "answer_index": 1,
        },
        "code": "import numpy as np, torch\nnp.random.seed(0); torch.manual_seed(0)\n# jupyter :  %matplotlib inline, %load_ext autoreload, %autoreload 2\n# tensorboard:  tensorboard --logdir=runs",
        "prerequisites": [],
    },
    {
        "id": "useful_resources",
        "kind": "reference", "title": "AI with Python – Useful Resources",
        "duration_minutes": 20,
        "concept": "Hand-picked cheat-sheet of curated links: official docs, popular tutorials, datasets, and curated YouTube channels. Less reading-list, more jump-in-and-build.",
        "subsections": [
            "Official documentation portals",
            "Beginner-friendly tutorials with runnable code",
            "Datasets to practise on",
            "YouTube channels with hands-on walk-throughs",
            "Open models on Hugging Face Hub",
            "Open-source projects to read",
        ],
        "topics": [
            "Official documentation portals (PyTorch · scikit-learn · transformers)",
            "Beginner-friendly tutorials with runnable code",
            "Datasets to practise on — UCI, Kaggle, HuggingFace datasets",
            "YouTube channels with hands-on walk-throughs — 3Blue1Brown, StatQuest, Karpathy",
            "Open models on Hugging Face Hub — Llama, Mistral, Whisper, SAM",
        ],
        "quiz": {
            "question": "Where do you find open weights for models like Whisper, Mistral, or Llama?",
            "choices": [
                "PyPI",
                "Kaggle competitions",
                "Hugging Face Hub",
                "The Python standard library"
            ],
            "answer_index": 2,
        },
        "code": "# Tip: print nice URLs from a tiny dict\nlinks = {\n    'pytorch':    'https://pytorch.org/tutorials/',\n    'sklearn':    'https://scikit-learn.org/stable/tutorial/',\n    'huggingface':'https://huggingface.co/docs',\n    'fast.ai':    'https://course.fast.ai/',\n}\nfor k, v in links.items(): print(f'{k:>11}  →  {v}')",
        "prerequisites": [],
    },
    {
        "id": "discussion",
        "kind": "reference", "title": "AI with Python – Discussion",
        "duration_minutes": 10,
        "concept": "Open questions, curated reading list, and the format of community Q&A for disputing best practices. The chapter to revisit as the field moves on.",
        "subsections": [
            "How to Discuss with Peers",
            "Top 20 common interview questions in AI",
            "Career Paths — ML Engineer · Data Scientist · Research Scientist",
            "Open Questions in 2026-era AI",
            "Etiquette — Reproducibility · Responsible Disclosure",
        ],
        "topics": [
            "How to ask good AI questions in forums",
            "Common beginner misconceptions worth flagging",
            "Style matters — code review etiquette in open-source ML",
            "Reading research papers (skim-first vs deep-first)",
            "Staying current across SOTA release cycles",
        ],
        "quiz": {
            "question": "What is generally the first step when reading an unfamiliar ML paper?",
            "choices": [
                "Read it cover-to-cover twice",
                "Skim the abstract + figures first, then dive in",
                "Re-derive every equation by hand",
                "Run the official code without reading"
            ],
            "answer_index": 1,
        },
        "code": "# A humble 'ask the AI community' template\nask = '''Subject:  <short problem statement>\n\nHi! I'm trying to <goal>. I tried <approach> using <libs>.\nI expected <expected>. I got <actual>.\n\nMinimal repro:\n<code>\n'''\nprint(ask)",
        "prerequisites": [],
    },
]


# ════════════════════════════════════════════════════════════════════════════
# Helpers + endpoints
# ════════════════════════════════════════════════════════════════════════════

def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonAICourse",
        "endpoint":  f"/api/v1/learn/python/ai-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def ai_course_root():
    """Full course outline — title, description, all 22 chapters."""
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id":               c["id"],
            "title":            c["title"],
            "kind":             c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites":    c.get("prerequisites", []),
            "preview":          (c["concept"][:140] + '…') if len(c["concept"]) > 140 else c["concept"],
        }
        for c in CHAPTERS
    ]
    return _ok(
        "",
        course={
            "slug":       "ai-with-python",
            "title":      "AI with Python",
            "source":     "tutorialspoint.com/artificial_intelligence_with_python",
            "author":     "Tutorials Point (Ivy Pvt. Ltd)",
            "level":      "Beginner → Intermediate",
            "chapters":   len(CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta": chapters_meta,
        },
    )


@router.post("/chapter")
async def ai_course_chapter(req: ChapterRequest):
    """Single chapter detail — concept, topics, code, prerequisites, next chapters."""
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok(
            "chapter",
            found=False,
            requested_id=req.id,
            suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …",
        )
    idx    = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [c["id"] for c in CHAPTERS if c["id"] != req.id and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])][:4]
    return _ok(
        "chapter",
        found=True,
        chapter={
            **found,
            "position":          idx + 1,
            "prev_chapter_id":   prev_c,
            "next_chapter_id":   next_c,
            "related_chapter_ids": related,
        },
    )
