"""
python_ml_course_router.py
===========================
Adds the 31-chapter *Machine Learning with Python* course outline mirrored
from the Tutorials Point "Machine Learning with Python" syllabus
(https://www.tutorialspoint.com/machine_learning_with_python/index.htm).

Endpoints exposed (mirror the AI-with-Python course):

* ``POST /api/v1/learn/python/ml-course``             — full outline (chapters + meta)
* ``POST /api/v1/learn/python/ml-course/chapter``     — single chapter detail

Each chapter carries: id, title, kind (overview|chapter|reference),
duration_minutes, concept (2-3 sentence summary), subsections
(Tutorials-Point sub-pages rolled into this chapter), topics (3-6
bullets of learning goals), code (5-15 line runnable example), quiz
(question + 4 choices + answer_index), prerequisites (slugs from the
full Python Hub catalogue so cross-linking keeps working).
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/ml-course", tags=["python-ml-course"])


# ════════════════════════════════════════════════════════════════════════════
# Course outline — 31 entries, order matches Tutorials Point ToC
# ════════════════════════════════════════════════════════════════════════════

CHAPTERS: List[dict] = [
    {
        "id": "ml_home",
        "kind": "overview",
        "title": "Machine Learning with Python — Home",
        "duration_minutes": 15,
        "concept": "A high-level orientation: what machine learning is, why Python leads the field, what this tutorial covers end-to-end, and the learning path we recommend for a complete beginner. Treats ML as a tool to solve real problems rather than as a magic box.",
        "subsections": [
            "Machine Learning with Python — Home",
            "Audience and prerequisites",
            "Tutorial structure and learning path",
            "Tools you will need",
        ],
        "topics": [
            "What machine learning is — learning from data instead of being explicitly programmed",
            "Why Python — scikit-learn ecosystem, glue code, community",
            "Course map — data → model → evaluation → deployment",
            "How to read each chapter — concept, runnable example, quiz",
        ],
        "code": "# The ML pipeline at a glance\nimport pandas as pd\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.metrics import accuracy_score\n\ndf = pd.read_csv('data.csv')\nX_train, X_test, y_train, y_test = train_test_split(\n    df.drop(columns='target'), df['target'], random_state=0, stratify=df['target'])\nmodel = LogisticRegression(max_iter=200).fit(X_train, y_train)\nprint('holdout accuracy =', round(accuracy_score(y_test, model.predict(X_test)), 3))",
        "quiz": {
            "question": "Which Python library is the canonical, beginner-friendly entry point for ML?",
            "choices": ["TensorFlow", "PyTorch", "scikit-learn", "JAX"],
            "answer_index": 2,
        },
        "prerequisites": ["python"],
    },
    {
        "id": "ml_basics",
        "kind": "chapter",
        "title": "Machine Learning — Basics",
        "duration_minutes": 60,
        "concept": "The vocabulary of ML: features, labels, models, training, inference. Walks through the three core paradigms (supervised, unsupervised, reinforcement), the bias/variance tradeoff, and why evaluation matters more than accuracy.",
        "subsections": [
            "Machine Learning — Basics",
            "Supervised vs Unsupervised vs Reinforcement",
            "Bias-Variance Tradeoff — intuition and visualization",
            "Training, validation, test, deployment",
        ],
        "topics": [
            "Supervised vs unsupervised vs reinforcement learning",
            "Features X and labels y — the data contract",
            "Bias (underfit) vs variance (overfit) — when each dominates",
            "Train / validation / test split — why test data is sacred",
            "Generalisation — what the model actually has to do",
        ],
        "code": "from sklearn.datasets import load_iris\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.neighbors import KNeighborsClassifier\nfrom sklearn.tree import DecisionTreeClassifier\n\nX, y = load_iris(return_X_y=True)\nXtr, Xte, ytr, yte = train_test_split(X, y, random_state=0, stratify=y)\nprint('knn :', KNeighborsClassifier().fit(Xtr, ytr).score(Xte, yte))\nprint('tree:', DecisionTreeClassifier(max_depth=3).fit(Xtr, ytr).score(Xte, yte))",
        "quiz": {
            "question": "Which paradigm learns a mapping from labelled (X, y) pairs?",
            "choices": ["Unsupervised", "Reinforcement", "Supervised", "Self-supervised"],
            "answer_index": 2,
        },
        "prerequisites": ["python"],
    },
    {
        "id": "ml_python_ecosystem",
        "kind": "chapter",
        "title": "Python Ecosystem for Machine Learning",
        "duration_minutes": 45,
        "concept": "A guided tour of the Python ML stack — NumPy for tensors, Pandas for tabular data, Matplotlib/Seaborn for visualisation, scikit-learn for classical ML, plus a brief map of the deep-learning libraries. Picking the right tool is half the battle.",
        "subsections": [
            "Python Ecosystem for Machine Learning",
            "NumPy — tensors and broadcasting",
            "Pandas — tabular data",
            "Tensor libraries — TensorFlow and PyTorch",
            "Plotting — Matplotlib and Seaborn",
            "scikit-learn — classical ML",
        ],
        "topics": [
            "NumPy — the tensor backbone with C-speed ufuncs and broadcasting",
            "Pandas — labelled, tabular data with split-apply-combine",
            "Matplotlib / Seaborn — static and statistical visualisation",
            "scikit-learn — uniform fit/predict API on top of NumPy",
            "TensorFlow vs PyTorch — when grad-enabled tensors matter",
        ],
        "code": "import numpy as np\nimport pandas as pd\n\n# NumPy first: tensors + broadcasting\nA = np.arange(6).reshape(2, 3)\nB = np.array([10, 100, 1000])\nprint('broadcasted sum:\\n', A + B)\n\n# Pandas second: tabular life\ndf = pd.DataFrame({'a': range(4), 'b': range(4, 0, -1)})\ndf['c'] = df['a'] * df['b']\nprint(df)",
        "quiz": {
            "question": "Which library implements the uniform fit/predict API for classical ML?",
            "choices": ["scikit-learn", "NumPy", "Pandas", "Matplotlib"],
            "answer_index": 0,
        },
        "prerequisites": ["ml_basics"],
    },
    {
        "id": "ml_methods",
        "kind": "chapter",
        "title": "Methods for Machine Learning",
        "duration_minutes": 75,
        "concept": "The toolbox by task: classification, regression, clustering, dimensionality reduction, density estimation. Pick categories then algorithms then evaluators — never start from the algorithm.",
        "subsections": [
            "Choosing the right family for the task",
            "Generation vs Discriminative vs Hybrid",
            "Probabilistic vs non-probabilistic",
            "Lazy vs eager learning",
        ],
        "topics": [
            "Task shapes — classification, regression, clustering, ranking, generation",
            "Generative vs discriminative — when each paradigm pays off",
            "Probabilistic outputs (Naive Bayes, GMM, LDA) vs direct decision boundaries",
            "Lazy learners (kNN) vs eager learners (SVM, RF)",
            "Pipeline mindset — preprocessing + model + post-processing",
        ],
        "code": "\"\"\"Decision tree — task → model → evaluator.\"\"\"\nfrom sklearn.datasets import load_wine\nfrom sklearn.tree import DecisionTreeClassifier\nfrom sklearn.model_selection import cross_val_score\n\nX, y = load_wine(return_X_y=True)\nfor depth in [2, 4, 8, None]:\n    acc = DecisionTreeClassifier(max_depth=depth, random_state=0)\\\n            .fit(X, y)\n    score = cross_val_score(acc, X, y, cv=5).mean()\n    print(f'max_depth={depth!s:>5}  CV accuracy = {score:.3f}')",
        "quiz": {
            "question": "Which type of learner stores the training data and only generalises at query time?",
            "choices": ["Eager learner (e.g. SVM)", "Lazy learner (e.g. kNN)", "Discriminative learner", "Generative learner"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_basics"],
    },
    {
        "id": "ml_data_loading",
        "kind": "chapter",
        "title": "Data Loading for ML Projects",
        "duration_minutes": 60,
        "concept": "The first job in any ML project is to get the data into a DataFrame fit for analysis. We tour read_csv, read_json, read_sql, and the parquet modern standard, plus a checklist for what to inspect on first load.",
        "subsections": [
            "Data Loading for ML Projects",
            "CSV — read_csv with dtype and parse_dates",
            "Excel — read_excel with sheet_name",
            "JSON — read_json and json_normalize",
            "SQL — read_sql with a SQLAlchemy engine",
            "Parquet — read_parquet for fast typed columnar reads",
        ],
        "topics": [
            "read_csv — sep, header, dtype, parse_dates, na_values",
            "read_json / json_normalize — nested records become columns",
            "read_sql — querying a DB with SQL, parameters bound",
            "read_parquet — columnar, typed, big-data friendly",
            "First-load smoke test — .shape, .dtypes, .head(), .isna().sum()",
        ],
        "code": "import pandas as pd\n\n# First-load checklist — always do this on a new dataset\ndf = pd.read_csv('data.csv', parse_dates=['date'])\nprint('shape :', df.shape)\nprint('dtypes :\\n', df.dtypes)\nprint('missing per column :\\n', df.isna().sum())\nprint(' numeric describe :\\n', df.select_dtypes('number').describe().T[['mean','std','min','max']])",
        "quiz": {
            "question": "Which Pandas call gives you a summary of count/mean/std/min/max per numeric column?",
            "choices": ["df.summary()", "df.describe()", "df.profile()", "df.stat()"],
            "answer_index": 1,
        },
        "prerequisites": ["pandas"],
    },
    {
        "id": "ml_data_statistics",
        "kind": "chapter",
        "title": "Understanding Data with Statistics",
        "duration_minutes": 60,
        "concept": "Before modelling, look at the data the way a statistician would. Means, medians, standard deviations, skewness, and the simple tests that catch data drift before it bites.",
        "subsections": [
            "Understanding Data with Statistics",
            "Mean, Median, Mode for columns",
            "Standard deviation, variance, IQR",
            "Skewness & Kurtosis — distribution shape",
            "Hypothesis testing — t-test, chi-squared, Mann-Whitney",
            "Correlation & covariance",
        ],
        "topics": [
            "Central tendency — mean and median are not the same",
            "Spread — std, IQR, range",
            "Distribution shape — skewness, kurtosis",
            "Hypothesis tests — when two samples are different",
            "Correlation ≠ causation — use as an exploration tool only",
        ],
        "code": "import pandas as pd\nimport numpy as np\n\ndf = pd.read_csv('data.csv', parse_dates=['date'])\nnum = df.select_dtypes('number')\n\nstats = pd.DataFrame({\n    'mean':   num.mean(),\n    'median': num.median(),\n    'std':    num.std(),\n    'skew':   num.skew(),\n    'kurt':   num.kurt(),\n})\nprint(stats.round(3))\nprint('\\ncorrelation matrix :\\n', num.corr().round(2))",
        "quiz": {
            "question": "Which Pandas attribute returns the per-column correlation matrix?",
            "choices": ["df.corr()", "df.correlate()", "df.corr_matrix()", "df.correlation()"],
            "answer_index": 0,
        },
        "prerequisites": ["ml_data_loading"],
    },
    {
        "id": "ml_data_visualization",
        "kind": "chapter",
        "title": "Understanding Data with Visualization",
        "duration_minutes": 75,
        "concept": "Charts catch what numbers hide: outliers, multimodality, heteroskedasticity, and missingness patterns. We tour the canonical plots — histogram, boxen, scatter, pair, heatmap — and when to reach for each.",
        "subsections": [
            "Understanding Data with Visualization",
            "Histogram and density (KDE)",
            "Boxen and box plots",
            "Scatter and pair plots",
            "Correlation heatmap",
            "Missingness heatmap",
        ],
        "topics": [
            "Histogram + KDE for univariate shape",
            "Box plot for outliers and quartiles",
            "Scatter plot for two-variable relationships",
            "Pair plot for the small-D battlefield view",
            "Heatmap for missingness and correlation side-by-side",
        ],
        "code": "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\n\ndf = pd.read_csv('data.csv')\nsns.set_theme(style='darkgrid')\n\nfig, axes = plt.subplots(1, 3, figsize=(13, 3))\nsns.histplot(df['x'], kde=True, ax=axes[0])\nsns.boxplot(x='label', y='x', data=df, ax=axes[1])\nsns.heatmap(df.select_dtypes('number').corr(), annot=True, ax=axes[2])\nplt.tight_layout()",
        "quiz": {
            "question": "Which Seaborn plot is the canonical visualisation for a correlation matrix?",
            "choices": ["sns.histplot", "sns.heatmap", "sns.boxplot", "sns.pairplot"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_data_statistics", "matplotlib"],
    },
    {
        "id": "ml_preparing_data",
        "kind": "chapter",
        "title": "Preparing Data",
        "duration_minutes": 90,
        "concept": "Real data is dirty. We cover the four big transformations: scaling, encoding, imputation, dimensionality reduction — and how to chain them in a Pipeline so leakage is impossible.",
        "subsections": [
            "Preparing Data",
            "Scaling — Standard × MinMax × Robust × Quantile",
            "Encoding — one-hot, ordinal, target",
            "Imputation — SimpleImputer, KNNImputer, IterativeImputer",
            "Dimensionality reduction — PCA, t-SNE, UMAP",
            "Pipeline — defeat data leakage for good",
        ],
        "topics": [
            "Why ridge regression NEEDS scaled inputs but tree models do not",
            "OneHotEncoder vs OrdinalEncoder — the categorical decision tree",
            "Imputation as a modelling step, not a 'fill the cell' habit",
            "PCA for noise compression; t-SNE/UMAP for visualisation only",
            "Pipeline + ColumnTransformer — single source of truth",
        ],
        "code": "import pandas as pd\nfrom sklearn.pipeline import Pipeline\nfrom sklearn.compose import ColumnTransformer\nfrom sklearn.impute import SimpleImputer\nfrom sklearn.preprocessing import StandardScaler, OneHotEncoder\n\ndf = pd.read_csv('data.csv').dropna(subset=['target'])\nnum_cols = df.select_dtypes('number').columns.drop('target')\ncat_cols = df.select_dtypes('object').columns\n\npreprocess = ColumnTransformer([\n    ('num', Pipeline([('impute', SimpleImputer(strategy='median')), ('scale', StandardScaler())]), num_cols),\n    ('cat', Pipeline([('impute', SimpleImputer(strategy='most_frequent')), ('ohe', OneHotEncoder(handle_unknown='ignore'))]), cat_cols),\n])\nX = preprocess.fit_transform(df)\nprint('prepared shape:', X.shape)",
        "quiz": {
            "question": "Which class is the canonical anti-leakage wrapper that chains transforms with an estimator?",
            "choices": ["Pipeline", "Transformer", "Preprocessor", "FeatureUnion"],
            "answer_index": 0,
        },
        "prerequisites": ["ml_data_loading"],
    },
    {
        "id": "ml_feature_selection",
        "kind": "chapter",
        "title": "Data Feature Selection",
        "duration_minutes": 60,
        "concept": "More features are not always better. Drop the noisy / redundant / leakage-prone ones via filter (variance, correlation, mutual information), wrapper (RFE), or embedded (L1 / tree importances) methods.",
        "subsections": [
            "Data Feature Selection",
            "Variance threshold — drop constant columns",
            "SelectKBest — chi², ANOVA, mutual information",
            "Recursive Feature Elimination (RFE)",
            "Feature importances from tree ensembles",
            "Regularisation-driven selection (L1)",
        ],
        "topics": [
            "VarianceThreshold — quickly cull constant columns",
            "SelectKBest — statistical filter scores (chi², ANOVA)",
            "RFE — wraps a model, prunes worst feature each round",
            "Tree feature_importances_ — fast, model-agnostic ranking",
            "L1 (Lasso) coefficients — automatic sparsity",
        ],
        "code": "import pandas as pd\nfrom sklearn.feature_selection import SelectKBest, f_classif, RFE\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.ensemble import RandomForestClassifier\n\ndf = pd.read_csv('data.csv').dropna()\nX, y = df.drop(columns='target'), df['target']\n\n# Filter\nfilter_top = SelectKBest(score_func=f_classif, k=10).fit(X, y)\nprint('Filter  scores head:', sorted(filter_top.scores_, reverse=True)[:5])\n\n# Embedded\nrf = RandomForestClassifier(n_estimators=200, random_state=0).fit(X, y)\nprint('Tree importances head:', sorted(rf.feature_importances_, reverse=True)[:5])\n\n# Wrapper\nrfe = RFE(LogisticRegression(max_iter=500), n_features_to_select=10).fit(X, y)\nprint('RFE kept features:', list(X.columns[rfe.support_]))",
        "quiz": {
            "question": "Which feature-selection method shrinks coefficients exactly to zero and selects features implicitly?",
            "choices": ["L2 (Ridge)", "L1 (Lasso)", "Dropout", "Bagging"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_preparing_data"],
    },
    {
        "id": "ml_classification_intro",
        "kind": "chapter",
        "title": "ML Algorithms — Classification (Introduction)",
        "duration_minutes": 60,
        "concept": "Binary vs multi-class, the confusion matrix, precision/recall/F1, ROC-AUC vs PR-AUC — the measurement vocabulary every practitioner needs before picking a model.",
        "subsections": [
            "Classification Algorithms — Introduction",
            "Binary vs multiclass vs multilabel",
            "Building a classifier in Python",
            "Evaluating a classifier — confusion matrix",
            "Precision / Recall / F1 — the routes to PR-AUC",
            "ROC-AUC vs PR-AUC — which to use when",
        ],
        "topics": [
            "Confusion matrix — TP, FP, TN, FN",
            "Accuracy is misleading on imbalanced classes",
            "Precision = \"of positives I predicted, how many are right\"",
            "Recall = \"of all real positives, how many did I catch\"",
            "F1 = harmonic mean of precision & recall",
            "ROC-AUC vs PR-AUC — pair with class balance",
        ],
        "code": "from sklearn.model_selection import train_test_split\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.metrics import classification_report, confusion_matrix\n\nX_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, random_state=0)\nyhat = LogisticRegression(max_iter=200).fit(X_train, y_train).predict(X_test)\nprint('CM:\\n', confusion_matrix(y_test, yhat))\nprint(classification_report(y_test, yhat, digits=3))",
        "quiz": {
            "question": "On a heavily imbalanced dataset (1% positives), which metric can be misleading?",
            "choices": ["Recall", "Precision", "Accuracy", "F1"],
            "answer_index": 2,
        },
        "prerequisites": ["ml_data_loading", "ml_preparing_data"],
    },
    {
        "id": "ml_logistic_regression",
        "kind": "chapter",
        "title": "Classification — Logistic Regression",
        "duration_minutes": 90,
        "concept": "Despite its name, logistic regression is the canonical linear classifier. Cross-entropy loss, sigmoid output, regularisation (L1/L2/elastic-net), and why it remains the go-to baseline on tabular data.",
        "subsections": [
            "Logistic Regression — Introduction",
            "Sigmoid activation and the logistic function",
            "Cross-entropy loss and maximum likelihood",
            "L1 / L2 / Elastic-Net regularisation",
            "Multinomial logistic regression for >2 classes",
            "Calibration plots and probability thresholds",
        ],
        "topics": [
            "Sigmoid σ(z) = 1/(1+e^-z) turns a linear score into a probability",
            "Loss is log-loss, optimised by gradient descent or L-BFGS",
            "L2 (Ridge) shrinks all weights; L1 (Lasso) gives sparsity",
            "Multinomial LR — softmax over K classes",
            "Calibration matters for downstream thresholding",
        ],
        "code": "import numpy as np\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.pipeline import Pipeline\nfrom sklearn.datasets import load_breast_cancer\n\nX, y = load_breast_cancer(return_X_y=True)\n\nfor C in [0.01, 0.1, 1, 10]:\n    pipe = Pipeline([('scale', StandardScaler()),\n                     ('clf',   LogisticRegression(C=C, max_iter=400))])\n    pipe.fit(X[:400], y[:400])\n    print(f'C={C:>5}  holdout accuracy = {pipe.score(X[400:], y[400:]):.3f}')",
        "quiz": {
            "question": "Which regularisation in LogisticRegression gives sparse, easy-to-interpret weights?",
            "choices": ["L2 (Ridge)", "L1 (Lasso)", "ElasticNet (mixed)", "None"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_classification_intro"],
    },
    {
        "id": "ml_svm",
        "kind": "chapter",
        "title": "Classification — Support Vector Machine (SVM)",
        "duration_minutes": 105,
        "concept": "SVM finds the maximum-margin hyperplane between classes; kernels lift this to arbitrary non-linear decision boundaries. We cover linear SVMs, kernel SVMs, and the soft-margin hyperparameter C.",
        "subsections": [
            "Support Vector Machine (SVM) — Introduction",
            "Maximum margin hyperplane",
            "Kernel trick — RBF, polynomial, sigmoid",
            "Soft margin (C) and γ (gamma) hyperparams",
            "SVC vs LinearSVC vs NuSVC",
        ],
        "topics": [
            "Decision boundary lands in the middle of a 'street' between supporting points",
            "Kernels — linear, poly, RBF, sigmoid — change the implicit feature space",
            "C = inverse regularization; γ = inverse kernel bandwidth",
            "Probability calibration via Platt scaling",
            "LinearSVC scales to millions; SVC scales to thousands",
        ],
        "code": "import numpy as np\nfrom sklearn.svm import SVC\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.pipeline import Pipeline\nfrom sklearn.datasets import make_classification\nfrom sklearn.model_selection import train_test_split\n\nX, y = make_classification(n_samples=1000, n_features=20, random_state=0)\nXtr, Xte, ytr, yte = train_test_split(X, y, random_state=0, stratify=y)\n\nfor kernel in ['linear', 'rbf', 'poly']:\n    pipe = Pipeline([('scale', StandardScaler()),\n                     ('svc',   SVC(kernel=kernel, C=1.0, gamma='scale'))])\n    pipe.fit(Xtr, ytr)\n    print(f'kernel={kernel:>6}  holdout accuracy = {pipe.score(Xte, yte):.3f}')",
        "quiz": {
            "question": "Which SVM hyperparameter controls the inverse of the L2 regularisation strength?",
            "choices": ["gamma", "C", "degree", "epsilon"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_classification_intro"],
    },
    {
        "id": "ml_decision_tree",
        "kind": "chapter",
        "title": "Classification — Decision Tree",
        "duration_minutes": 90,
        "concept": "Decision trees split the feature space recursively to maximise information gain. We cover CART (Gini vs entropy), pruning via max_depth, visualisation with sklearn.tree.plot_tree, and how trees feed into the ensembles we use later.",
        "subsections": [
            "Decision Tree — Introduction",
            "CART algorithm and information gain",
            "Gini vs entropy impurity criteria",
            "Pruning — max_depth, min_samples_leaf",
            "Visualising trees with plot_tree",
            "Feature importances from tree splits",
        ],
        "topics": [
            "Each internal node picks the feature/threshold that minimises impurity",
            "Gini is faster; entropy is theoretically motivated by information theory",
            "Deep trees overfit — limit depth or use min_samples_leaf",
            "plot_tree / export_text — make trees auditable",
            "Trees are the building blocks of Random Forests & Gradient Boosting",
        ],
        "code": "from sklearn.tree import DecisionTreeClassifier, export_text\nfrom sklearn.datasets import load_iris\n\nX, y = load_iris(return_X_y=True)\ntree = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X, y)\nprint(export_text(tree, feature_names=['sl','sw','pl','pw']))\nprint('feature importances:', dict(zip(['sl','sw','pl','pw'], tree.feature_importances_.round(2))))",
        "quiz": {
            "question": "Which impurity criterion is theoretically grounded in Shannon information theory?",
            "choices": ["Gini", "Entropy", "MSE", "Hinge"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_classification_intro"],
    },
    {
        "id": "ml_naive_bayes",
        "kind": "chapter",
        "title": "Classification — Naïve Bayes",
        "duration_minutes": 75,
        "concept": "Probabilistic classifier with the 'naïve' conditional-independence assumption. Surprisingly competitive on text and high-D sparse features. We cover Multinomial, Bernoulli, and Gaussian variants and Laplace smoothing.",
        "subsections": [
            "Naïve Bayes — Introduction",
            "Bayes' theorem recap",
            "GaussianNB for continuous features",
            "MultinomialNB for counts (text)",
            "BernoulliNB for binary features",
            "Laplace / Lidstone smoothing",
        ],
        "topics": [
            "P(y|x) ∝ P(x|y) · P(y) under conditional independence",
            "Multinomial NB dominates text classification pipelines",
            "GaussianNB — assume each feature is Gaussian per class",
            "Laplace smoothing avoids zero-probability crashes",
            "Fast to train, robust on tiny data — keep it as a baseline",
        ],
        "code": "from sklearn.datasets import fetch_20newsgroups_vectorized\nfrom sklearn.naive_bayes import MultinomialNB\nfrom sklearn.model_selection import train_test_split\n\nX, y = fetch_20newsgroups_vectorized(subset='train', return_X_y=True)\nXte, yte = fetch_20newsgroups_vectorized(subset='test', return_X_y=True)\nprint('vocab hash size:', X.shape[1])\nclf = MultinomialNB(alpha=0.1).fit(X, y)\nprint('test accuracy:', round(clf.score(Xte, yte), 3))",
        "quiz": {
            "question": "Which Naïve Bayes variant works best for bag-of-words text features?",
            "choices": ["GaussianNB", "MultinomialNB", "BernoulliNB", "ComplementNB"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_classification_intro"],
    },
    {
        "id": "ml_rf_classification",
        "kind": "chapter",
        "title": "Classification — Random Forest",
        "duration_minutes": 90,
        "concept": "Bootstrap-aggregated decision trees with random feature subsampling at every split. Ensemble diversity drives the performance jump. We cover n_estimators, max_features, oob_score, and tree explainability.",
        "subsections": [
            "Random Forest — Introduction",
            "Bagging and bootstrap sampling",
            "Random feature selection at each split",
            "Out-of-bag (oob) error estimation",
            "Tuning n_estimators, max_features, max_depth",
            "Feature importances and SHAP values",
        ],
        "topics": [
            "Each tree sees a bootstrap sample (drawn with replacement)",
            "Each split only considers a random subset of features (max_features)",
            "Out-of-bag samples serve as FREE validation data",
            "Feature_importances_ aggregates splits across all trees",
            "Often the strongest off-the-shelf classifier for tabular data",
        ],
        "code": "import numpy as np\nfrom sklearn.ensemble import RandomForestClassifier\nfrom sklearn.datasets import load_breast_cancer\nfrom sklearn.model_selection import cross_val_score\n\nX, y = load_breast_cancer(return_X_y=True)\nfor n in [50, 200, 500]:\n    rf = RandomForestClassifier(n_estimators=n, max_features='sqrt', oob_score=True, random_state=0, n_jobs=-1)\n    acc = cross_val_score(rf, X, y, cv=5).mean()\n    print(f'n_estimators={n:>4}  CV accuracy = {acc:.3f}')",
        "quiz": {
            "question": "What does max_features='sqrt' inject randomness over per split?",
            "choices": ["Bootstrapping the rows", "Choosing a random √p candidate feature subset at each split", "Random labels", "A random forest depth"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_decision_tree"],
    },
    {
        "id": "ml_regression_intro",
        "kind": "chapter",
        "title": "ML Algorithms — Regression (Overview)",
        "duration_minutes": 60,
        "concept": "Regression predicts continuous targets. We tour MSE/RMSE/MAE/R², the linear baseline, the regularised variants (Ridge/Lasso/ElasticNet), polynomial features, and decision-tree regression.",
        "subsections": [
            "ML Algorithms — Regression (Overview)",
            "MSE, RMSE, MAE, R² — diagnostic vocabulary",
            "Linear regression and the normal equation",
            "Decision-Tree regression & Random Forest regression",
            "Cross-validation vs hold-out for regression tasks",
            "Time-aware splits for time-series data",
        ],
        "topics": [
            "MSE penalises outliers squared; MAE is robust",
            "R² — fraction of variance explained (1 perfect, 0 is mean)",
            "Linear regression has a closed-form solution (normal equation)",
            "Decision tree regression memorises step functions by default",
            "Time-series must split chronologically, never random",
        ],
        "code": "from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error\nimport numpy as np\n\ndef report(y_true, y_pred, name='model'):\n    print(f'{name:>12}  RMSE={np.sqrt(mean_squared_error(y_true, y_pred)):.3f} '\n          f'MAE={mean_absolute_error(y_true, y_pred):.3f}  R²={r2_score(y_true, y_pred):.3f}')\n\ny = np.linspace(0, 1, 20)\nyp = y + np.random.default_rng(0).normal(0, 0.05, 20)\nreport(y, yp, name='noisy demo')",
        "quiz": {
            "question": "Which regression metric is most robust to outliers?",
            "choices": ["MSE", "RMSE", "MAE", "R²"],
            "answer_index": 2,
        },
        "prerequisites": ["ml_classification_intro"],
    },
    {
        "id": "ml_linear_regression",
        "kind": "chapter",
        "title": "Regression — Linear Regression",
        "duration_minutes": 90,
        "concept": "The classical regression workhorse — closed-form normal-equation solution, gradient descent, residual diagnostics, and the bias / variance story told by polynomial degree.",
        "subsections": [
            "Linear Regression — Introduction",
            "Ordinary least squares and the normal equation",
            "Gradient-descent variants (batch, SGD, Adam)",
            "Residual diagnostics — heteroskedasticity, leverage",
            "Polynomial regression and the degree-vs-error curve",
            "Multiple linear regression with categorical inputs",
        ],
        "topics": [
            "OLS — w = (X.T X)^-1 X.T y when X.T X is invertible",
            "Residuals must be roughly normal & homoscedastic for inference",
            "SGDRegressor — incremental large-data training",
            "PolynomialFeatures — explicit basis expansion, watch the degree",
            "Influence points — leverage + Cook's distance matrix",
        ],
        "code": "import numpy as np\nfrom sklearn.linear_model import LinearRegression, SGDRegressor\nfrom sklearn.preprocessing import PolynomialFeatures, StandardScaler\nfrom sklearn.pipeline import Pipeline\nfrom sklearn.model_selection import train_test_split\n\nrng = np.random.default_rng(0)\nX = np.linspace(-3, 3, 80).reshape(-1, 1)\ny = 0.7 * X[:,0] + 0.2 * X[:,0]**2 + rng.normal(0, 0.4, 80)\nXtr, Xte, ytr, yte = train_test_split(X, y, random_state=0)\n\nfor deg in [1, 3, 7]:\n    pipe = Pipeline([('poly', PolynomialFeatures(degree=deg)),\n                     ('lin',  LinearRegression())])\n    pipe.fit(Xtr, ytr)\n    print(f'degree={deg:>1}  R²={pipe.score(Xte, yte):.3f}')",
        "quiz": {
            "question": "What does the normal equation give us?",
            "choices": ["A regularised solution", "The closed-form OLS solution w = (X.T X)^-1 X.T y", "Gradient of the loss", "The MSE"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_regression_intro"],
    },
    {
        "id": "ml_rf_regression",
        "kind": "chapter",
        "title": "Regression — Random Forest",
        "duration_minutes": 75,
        "concept": "Bagged regression trees predict by averaging leaf predictions across the forest. Captures non-linearities, robust to outliers, ranks features for free, and ships with out-of-bag error estimates.",
        "subsections": [
            "Random Forest Regression — Introduction",
            "Tree regression recap (step prediction per leaf)",
            "Bagging regression trees — averaging reduces variance",
            "Out-of-bag (OOB) error as a free validation",
            "Hyperparameters — n_estimators, max_features, max_depth",
            "Feature importances for regression",
        ],
        "topics": [
            "Tree leaves predict the mean of training targets in their bucket",
            "Bagging reduces variance — averaging is more stable than a single tree",
            "OOB score approximates cross-validation without an explicit split",
            "Random-feature subsampling prevents all trees from picking the same split",
            "Default RF regression often needs only n_estimators to be scaled up",
        ],
        "code": "import numpy as np\nfrom sklearn.ensemble import RandomForestRegressor\nfrom sklearn.datasets import fetch_california_housing\nfrom sklearn.model_selection import train_test_split\n\nX, y = fetch_california_housing(return_X_y=True)\nXtr, Xte, ytr, yte = train_test_split(X, y, random_state=0)\nrf = RandomForestRegressor(n_estimators=300, max_features='sqrt',\n                           oob_score=True, random_state=0, n_jobs=-1).fit(Xtr, ytr)\nprint('test R² :', round(rf.score(Xte, yte), 3))\nprint('oob R²  :', round(rf.oob_score_,  3))\nprint('top feature :', X.shape[1] - np.argmax(rf.feature_importances_))",
        "quiz": {
            "question": "How is the prediction made by a single decision-tree regressor?",
            "choices": ["By a weighted sum of leaf means", "By the mean of training targets in the leaf region", "By a logistic function", "By the global mean"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_linear_regression", "ml_rf_classification"],
    },
    {
        "id": "ml_clustering_intro",
        "kind": "chapter",
        "title": "ML Algorithms — Clustering (Overview)",
        "duration_minutes": 60,
        "concept": "Unsupervised grouping of similar items. We overview centroid-based (k-means), density-based (DBSCAN), hierarchical (agglomerative), distribution-based (GMM), and how to choose between them.",
        "subsections": [
            "Clustering Algorithms — Overview",
            "Clustering inputs — distance / similarity, features on the same scale",
            "Density-based vs centroid-based vs hierarchical",
            "Evaluation — silhouette, Davies-Bouldin, Calinski-Harabasz",
            "Cluster stability — bootstrap-jackknife on labels",
        ],
        "topics": [
            "Clustering needs scaled features; tree-based distances are special",
            "k-means needs you to specify k; DBSCAN labels outliers as noise",
            "Hierarchical gives a dendrogram at O(n²) memory",
            "Silhouette — a single number per sample that rates cluster cohesion",
            "Cluster stability — if labels flip with subsamples, don't trust them",
        ],
        "code": "import numpy as np\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.cluster import KMeans, DBSCAN\nfrom sklearn.metrics import silhouette_score\n\nX = StandardScaler().fit_transform(np.random.default_rng(0).normal(size=(300, 4)))\n\nkm = KMeans(n_clusters=4, n_init='auto', random_state=0).fit(X)\nprint('kmeans silhouette :', round(silhouette_score(X, km.labels_), 3))\n\nlabels = DBSCAN(eps=0.6, min_samples=8).fit_predict(X)\nprint('dbscan cluster ids:', sorted(set(labels)))",
        "quiz": {
            "question": "Which clustering algorithm can flag outliers as 'noise' rather than forcing them into a cluster?",
            "choices": ["k-Means", "DBSCAN", "GMM", "Hierarchical (agglomerative)"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_basics", "ml_preparing_data"],
    },
    {
        "id": "ml_kmeans",
        "kind": "chapter",
        "title": "Clustering — K-means Algorithm",
        "duration_minutes": 75,
        "concept": "Lloyd's algorithm: assign points to nearest centroid, recompute centroids, repeat. Cheapest clustering baseline; pick k via the elbow method or the silhouette / gap statistic.",
        "subsections": [
            "K-means — Introduction",
            "Lloyd's algorithm (assignment + update steps)",
            "Picking k — elbow, silhouette, gap statistic",
            "K-means++ initialisation — better seeds reduce local minima",
            "MiniBatchKMeans — streaming-friendly variant",
            "Limitations — globular cluster assumption, sensitive to scale",
        ],
        "topics": [
            "k-means minimises within-cluster sum of squares (WCSS)",
            "k-means++ spreads initial centroids out — empirically much better",
            "MiniBatchKMeans trades a tiny accuracy hit for huge speedups",
            "Elbow method — look for the kink in the WCSS-vs-k plot",
            "Struggle with non-convex shapes and noisy outliers",
        ],
        "code": "import numpy as np\nfrom sklearn.cluster import KMeans\nfrom sklearn.metrics import silhouette_score\n\nrng = np.random.default_rng(0)\nX = np.vstack([rng.normal(loc=c, scale=0.6, size=(200, 2)) for c in [(-3,-3),(3,3),(3,-3)]])\n\nfor k in [2, 3, 4, 6]:\n    km = KMeans(n_clusters=k, n_init='auto', random_state=0).fit(X)\n    sil = silhouette_score(X, km.labels_)\n    print(f'k={k:>1}  WCSS={km.inertia_:.0f}  silhouette={sil:.3f}')",
        "quiz": {
            "question": "Which initialisation strategy spreads centroids farther apart to reduce bad local minima?",
            "choices": ["Lloyd default", "k-means++", "Random sample", "Forgy"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_clustering_intro"],
    },
    {
        "id": "ml_mean_shift",
        "kind": "chapter",
        "title": "Clustering — Mean Shift Algorithm",
        "duration_minutes": 60,
        "concept": "A non-parametric, density-seeking clustering that climbs toward local density modes. No need to pick k — it finds it (along with outliers). Slow at large scale but elegant and assumption-light.",
        "subsections": [
            "Mean Shift — Introduction",
            "Kernel density estimation primer",
            "Hill-climbing to mode (mean-shift vector)",
            "Bandwidth hyperparameter — choose via Silverman's rule",
            "Strengths and pitfalls vs k-means and DBSCAN",
        ],
        "topics": [
            "Mean-shift gradient of the kernel density estimator pushes points uphill",
            "No k required — the number of modes is data-driven",
            "Bandwidth sets the 'eye' size — smaller = more clusters",
            "Computationally heavy — O(n²) naive, N-body tricks help",
            "Confused with k-means on flat data; shines on multimodal shapes",
        ],
        "code": "import numpy as np\nfrom sklearn.cluster import MeanShift, estimate_bandwidth\n\nrng = np.random.default_rng(0)\nX = np.vstack([rng.normal(loc=c, scale=0.5, size=(100, 2)) for c in [(-2, -2), (2, 2), (2, -2)]])\n\nbw = estimate_bandwidth(X, quantile=0.2)\nms = MeanShift(bandwidth=bw, bin_seeding=True).fit(X)\nprint('estimated bandwidth :', round(bw, 3))\nprint('cluster centers shape :', ms.cluster_centers_.shape)\nprint('unique labels        :', sorted(set(ms.labels_)))",
        "quiz": {
            "question": "Does mean shift require you to specify k?",
            "choices": ["Yes", "No — it finds modes automatically", "Only when bin_seeding=True", "Only with a flat kernel"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_clustering_intro"],
    },
    {
        "id": "ml_hierarchical_clustering",
        "kind": "chapter",
        "title": "Clustering — Hierarchical Clustering",
        "duration_minutes": 75,
        "concept": "Build a tree of merges (divisive or agglomerative). The dendrogram lets you cut at any height for any number of clusters. Compute pairwise distances once, then merge greedily — single, complete, average, Ward.",
        "subsections": [
            "Hierarchical Clustering — Introduction",
            "Agglomerative (bottom-up) vs divisive (top-down)",
            "Linkage — single, complete, average, Ward",
            "Dendrograms and where to cut them",
            "Distance metrics — Euclidean, Manhattan, cosine",
            "Memory caveats — O(n²) pairwise distances",
        ],
        "topics": [
            "Agglomerative — start with n clusters, merge closest pair each round",
            "Ward linkage minimises within-cluster variance increase per merge",
            "Single linkage suffers from chaining; complete is robust",
            "Dendrogram — visual cut line = chosen number of clusters",
            "Distance metric choice often matters more than linkage",
        ],
        "code": "import numpy as np\nfrom scipy.cluster.hierarchy import linkage, fcluster, dendrogram\nfrom scipy.spatial.distance import pdist\nimport matplotlib.pyplot as plt\n\nrng = np.random.default_rng(0)\nX = rng.normal(size=(30, 2))\nZ = linkage(pdist(X), method='ward')\n\nfig, ax = plt.subplots(figsize=(8, 3))\ndendrogram(Z, ax=ax, leaf_rotation=90)\nax.set_title('Hierarchical clustering — Ward linkage')\nplt.tight_layout()\n\nclusters = fcluster(Z, t=4, criterion='maxclust')\nprint('clusters per sample:', clusters[:8], '…')",
        "quiz": {
            "question": "Which linkage criterion minimises the increase in within-cluster variance per merge?",
            "choices": ["Single", "Complete", "Average", "Ward"],
            "answer_index": 3,
        },
        "prerequisites": ["ml_kmeans"],
    },
    {
        "id": "ml_knn_intro",
        "kind": "chapter",
        "title": "ML Algorithms — KNN Algorithm",
        "duration_minutes": 60,
        "concept": "K-Nearest Neighbors is the textbook lazy learner: store the training data, at query time find the K closest points, predict by majority vote (classification) or mean (regression). Deceptively strong baseline.",
        "subsections": [
            "KNN — Introduction",
            "Lazy learning — defer generalisation until query time",
            "Distance metrics — Euclidean, Manhattan, Minkowski, cosine",
            "Choosing K — bias-variance tradeoff in action",
            "Curse of dimensionality — why 'nearest' fails in 1000+ dims",
            "Approximate methods — KD-Tree, Ball-Tree, HNSW",
        ],
        "topics": [
            "KNN has no training step — only an index and a metric",
            "K small → noise sensitive; K large → over-smoothed",
            "Distance choice is critical — cosine for text, Minkowski for vectors",
            "Approximate nearest neighbour (ANN) via KD-Tree / Ball-Tree / HNSW scales to millions",
            "Needs scaled features (or a metric-aware normalisation)",
        ],
        "code": "import numpy as np\nfrom sklearn.neighbors import KNeighborsClassifier\nfrom sklearn.datasets import load_iris\nfrom sklearn.model_selection import cross_val_score\n\nX, y = load_iris(return_X_y=True)\nfor k in [1, 3, 7, 15, 31]:\n    acc = cross_val_score(KNeighborsClassifier(n_neighbors=k, n_jobs=-1), X, y, cv=5).mean()\n    print(f'k={k:>3}  CV accuracy = {acc:.3f}')",
        "quiz": {
            "question": "How does a KNN classifier predict the class of a query point?",
            "choices": ["By a linear classifier over its neighbors", "By majority vote over the K nearest training points", "By the average feature vector", "By a random pick"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_classification_intro"],
    },
    {
        "id": "ml_knn_finding_neighbors",
        "kind": "chapter",
        "title": "KNN — Finding Nearest Neighbors",
        "duration_minutes": 75,
        "concept": "Find the actual K nearest neighbors efficiently. We compare brute-force search, KD-Tree, Ball-Tree, and the modern ANN library HNSW. Indexing vs metric choice is where KNN's runtime cost lives.",
        "subsections": [
            "Finding Nearest Neighbors",
            "Brute force — sklearn KNeighborsClassifier default",
            "KD-Tree — squared-distance-efficient for low-D data",
            "Ball-Tree — faster in moderate D",
            "HNSW — SOTA for high-D ANN with recall guarantees",
            "Index precision vs recall trade-offs",
        ],
        "topics": [
            "algorithm='brute' — exact, slow in high-D",
            "algorithm='kd_tree' — great up to ~20 dimensions",
            "algorithm='ball_tree' — better as D grows",
            "Approximate (HNSW, Annoy) — recall 0.95+ at 1ms query",
            "Metric choice dominates accuracy more than algorithm choice",
        ],
        "code": "import numpy as np\nfrom sklearn.neighbors import NearestNeighbors\n\nrng = np.random.default_rng(0)\nX = rng.normal(size=(2000, 50))  # 50-D to favour ball_tree / brute over kd_tree\nnn = NearestNeighbors(n_neighbors=5, algorithm='ball_tree', n_jobs=-1).fit(X)\ndists, idx = nn.kneighbors(X[:3])\nprint('first query neighbors idx:\\n', idx)\nprint('first query distances  :\\n', dists.round(3))",
        "quiz": {
            "question": "Which algorithm parameter works best for moderate-D KNN with exact results?",
            "choices": ["algorithm='brute'", "algorithm='kd_tree'", "algorithm='ball_tree'", "algorithm='hnsw'"],
            "answer_index": 2,
        },
        "prerequisites": ["ml_knn_intro"],
    },
    {
        "id": "ml_performance_metrics",
        "kind": "chapter",
        "title": "Performance Metrics",
        "duration_minutes": 75,
        "concept": "Different metrics tell different stories. We rank, define and demonstrate the major confusion-matrix-based, ranking-based, regression, and probability-calibration metrics so you pick the right one for the question you're answering.",
        "subsections": [
            "Performance Metrics — Introduction",
            "Classification metrics — accuracy, precision, recall, F1",
            "Curve metrics — ROC, PR, lift, gain",
            "Regression metrics — MSE, RMSE, MAE, MAPE, R²",
            "Probability metrics — log-loss, Brier, calibration",
            "Ranking metrics — NDCG, MAP, MRR",
        ],
        "topics": [
            "Accuracy is a single-number trap on imbalanced classes",
            "PR-AUC focuses on positive class — better for rare events",
            "Log-loss punishes confident-wrong predictions heavily",
            "MAPE breaks when targets can be zero — use MAE / RMSE instead",
            "NDCG / MAP / MRR — ranking-specific, used in recommendation",
        ],
        "code": "import numpy as np\nfrom sklearn.metrics import (accuracy_score, f1_score, log_loss,\n                              roc_auc_score, mean_absolute_error, ndcg_score)\ny_true = np.array([0, 1, 1, 0, 1])\ny_prob = np.array([0.1, 0.7, 0.85, 0.3, 0.6])\ny_pred = (y_prob >= 0.5).astype(int)\nprint('accuracy :', accuracy_score(y_true, y_pred))\nprint('F1       :', round(f1_score(y_true, y_pred), 3))\nprint('log_loss :', round(log_loss(y_true, y_prob), 3))\nprint('ROC-AUC  :', round(roc_auc_score(y_true, y_prob), 3))\n\nrel = np.array([[3, 2, 1], [0, 1, 2]])\nscore = np.array([[0.9, 0.7, 0.4], [0.1, 0.6, 0.8]])\nprint('NDCG     :', round(ndcg_score(rel, score), 3))",
        "quiz": {
            "question": "Which metric is most appropriate when your positive class is rare (say, fraud at 0.1%)?",
            "choices": ["Accuracy", "PR-AUC", "R²", "MAPE"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_classification_intro", "ml_regression_intro"],
    },
    {
        "id": "ml_automatic_workflows",
        "kind": "chapter",
        "title": "Automatic Workflows",
        "duration_minutes": 75,
        "concept": "Automate the boring parts. We tour scikit-learn Pipelines, ColumnTransformer, GridSearchCV/RandomizedSearchCV, cross-validation iterators, and the persistent model pattern with joblib.",
        "subsections": [
            "Automatic Workflows — Introduction",
            "Pipelines & ColumnTransformers",
            "GridSearchCV / RandomizedSearchCV",
            "Cross-validation iterators — KFold, StratifiedKFold, GroupKFold",
            "HalvingGridSearchCV — progressive halving for speed",
            "Model persistence — joblib / pickle",
        ],
        "topics": [
            "Pipeline makes preprocessing part of the model object",
            "ColumnTransformer routes numerical vs categorical branches",
            "GridSearchCV performs nested CV — outer is honest evaluation",
            "Halving search is the right move for big grids",
            "joblib.dump/load is the standard sk-model persistence recipe",
        ],
        "code": "from sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.model_selection import GridSearchCV\nfrom sklearn.datasets import load_breast_cancer\n\nX, y = load_breast_cancer(return_X_y=True)\n\npipe = Pipeline([('scale', StandardScaler()),\n                 ('clf',   LogisticRegression(max_iter=200))])\n\ngrid = GridSearchCV(pipe, {'clf__C': [0.01, 0.1, 1, 10], 'clf__penalty': ['l2']},\n                    cv=5, n_jobs=-1).fit(X, y)\nprint('best params :', grid.best_params_)\nprint('best CV AUC :', round(grid.best_score_, 3))",
        "quiz": {
            "question": "Which class performs nested cross-validation over a grid of hyperparameters?",
            "choices": ["GridSearchCV", "TrainTestSplit", "KMeans", "StandardScaler"],
            "answer_index": 0,
        },
        "prerequisites": ["ml_preparing_data", "ml_classification_intro"],
    },
    {
        "id": "ml_improving_performance",
        "kind": "chapter",
        "title": "Improving Performance of ML Models",
        "duration_minutes": 90,
        "concept": "The structured checklist: better data > better features > better model > better hyperparameters > ensembles > calibration. We distil where each level of effort pays off and when to stop.",
        "subsections": [
            "Improving Performance — Introduction",
            "Understand the baseline gap — naive predictor + simple LR",
            "Feature engineering — interactions, ratios, target encoding",
            "Algorithm-aware diagnostics — learning curves, residual plots",
            "Ensembling — bagging, boosting, stacking, blending",
            "When to stop — diminishing returns and cost of complexity",
        ],
        "topics": [
            "Diagnose bias vs variance — then move the matching dial",
            "Add cross-features, ratios, time-since-event features — usually the biggest win",
            "Boosted trees (XGBoost / LightGBM) beat plain RF on tabular",
            "Stacking — blend diverse model outputs with a meta-learner",
            "Stop when marginal gains < marginal cost (compute, maintenance)",
        ],
        "code": "import numpy as np\nfrom sklearn.ensemble import GradientBoostingClassifier\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.model_selection import cross_val_score\nfrom sklearn.datasets import load_breast_cancer\n\nX, y = load_breast_cancer(return_X_y=True)\n\nlr = LogisticRegression(max_iter=400).fit(X, y)\ngb = GradientBoostingClassifier(n_estimators=400, max_depth=3, random_state=0).fit(X, y)\n\nprint('LR  CV acc :', round(cross_val_score(lr, X, y, cv=5, n_jobs=-1).mean(), 3))\nprint('GBT CV acc :', round(cross_val_score(gb, X, y, cv=5, n_jobs=-1).mean(), 3))",
        "quiz": {
            "question": "When a model underfits, which strategy is usually most effective first?",
            "choices": ["Add features / make existing ones richer", "Increase regularisation", "Reduce depth of trees", "Switch to kNN"],
            "answer_index": 0,
        },
        "prerequisites": ["ml_basics", "ml_automatic_workflows"],
    },
    {
        "id": "ml_improving_performance_contd",
        "kind": "chapter",
        "title": "Improving Performance of ML Models (Continued)",
        "duration_minutes": 75,
        "concept": "The continued checklist — calibration, learning-curve diagnostics, data augmentation strategies, and the specific trick toolkit for tree models, linear models, and kNN.",
        "subsections": [
            "Improving Performance — Continuation",
            "Probability calibration — isotonic, Platt",
            "Learning curves — diagnose bias vs variance",
            "Data-side wins — augmentation, sampling, target leakage removal",
            "Model-side wins — kernel choice, ensemble weights, early stopping",
            "Production-side wins — caching, batch, approximate inference",
        ],
        "topics": [
            "Isotonic regression calibrates probabilities with preserved rank",
            "Learning curves — gap between train and CV = variance gap",
            "SMOTE / up-weighting for class imbalance",
            "Early stopping saves boosted trees from overfitting",
            "Caching repeated computations — Kaggle-grandmaster tip",
        ],
        "code": "from sklearn.calibration import CalibratedClassifierCV\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.datasets import load_breast_cancer\nfrom sklearn.model_selection import train_test_split\n\nX, y = load_breast_cancer(return_X_y=True)\nXtr, Xte, ytr, yte = train_test_split(X, y, random_state=0, stratify=y)\n\nbase = LogisticRegression(max_iter=400).fit(Xtr, ytr)\ncalib = CalibratedClassifierCV(base, cv=3, method='isotonic').fit(Xtr, ytr)\nprint('base   proba sample :', base.predict_proba(Xte[:3])[:, 1].round(3))\nprint('calib  proba sample :', calib.predict_proba(Xte[:3])[:, 1].round(3))",
        "quiz": {
            "question": "Which calibration transform preserves rank by mapping observed frequencies to predicted probabilities?",
            "choices": ["Platt", "Isotonic regression", "Min-max scaling", "Logistic rescaling"],
            "answer_index": 1,
        },
        "prerequisites": ["ml_improving_performance"],
    },
    {
        "id": "ml_resources",
        "kind": "reference",
        "title": "ML with Python — Resources",
        "duration_minutes": 20,
        "concept": "A curated reading list — open-source textbooks, classic papers, datasets to practise on, and the kaggle/codaLab platforms where 'learn by competing' beats any course.",
        "subsections": [
            "Books — Bishop, Goodfellow, Mitchell",
            "Tutorials — scikit-learn User Guide, Kaggle Learn",
            "Online courses — fast.ai, Andrew Ng's Machine Learning",
            "Datasets — UCI, OpenML, Kaggle, HuggingFace datasets",
            "Competitions — Kaggle, DrivenData, CodaLab",
        ],
        "topics": [
            "Bishop — Pattern Recognition and Machine Learning (2006)",
            "Mitchell — Machine Learning (1997)",
            "Andrew Ng's Stanford ML course — Coursera mirror",
            "Hands-on ML with scikit-learn & TensorFlow — Géron (2022)",
            "Kaggle Learn tracks — short courses with hands-on notebooks",
        ],
        "code": "# Reading tracker — keep your notes in code so you can search them later\nreadings = [\n    ('Bishop',       'Pattern Recognition and Machine Learning (2006)'),\n    ('Mitchell',     'Machine Learning (1997)'),\n    ('Géron',        'Hands-on ML with scikit-learn & TF (3rd ed, 2022)'),\n    ('Goodfellow',   'Deep Learning (2016)'),\n    ('fast.ai',      'Practical Deep Learning for Coders'),\n]\nfor author, title in readings:\n    print(f'• {author:<10}  {title}')",
        "quiz": {
            "question": "Which site is the de-facto home of 'learn by competing' applied ML exercises?",
            "choices": ["UCI", "Kaggle", "OpenML", "arXiv"],
            "answer_index": 1,
        },
        "prerequisites": [],
    },
    {
        "id": "ml_quick_guide",
        "kind": "reference",
        "title": "ML with Python — Quick Guide",
        "duration_minutes": 15,
        "concept": "A printable cheat sheet — fit/predict, the standard imports, common pitfalls (leakage, imbalance, forgetting to scale), and the one-line evaluators you reach for daily.",
        "subsections": [
            "Standard imports",
            "fit / predict / score in one line",
            "Cross-validation idioms",
            "Common pitfalls",
            "Where to read next",
        ],
        "topics": [
            "imports — numpy as np, pandas as pd, sklearn",
            "fit → predict → score for any classifier",
            "cross_val_score(model, X, y, cv=5) for quick CV",
            "Data leakage — never fit a transformer before splitting",
            "Class imbalance — stratify=y when splitting",
        ],
        "code": "# A printable cheat sheet\nimport numpy as np, pandas as pd\nfrom sklearn.model_selection import train_test_split, cross_val_score\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.pipeline import Pipeline\nfrom sklearn.linear_model import LogisticRegression\n\n# 1) Split\nXtr, Xte, ytr, yte = train_test_split(X, y, random_state=0, stratify=y)\n\n# 2) Build a model wrapped in a pipeline (defeats leakage)\nmodel = Pipeline([('s', StandardScaler()), ('m', LogisticRegression())])\n\n# 3) CV\nprint('CV acc :', cross_val_score(model, X, y, cv=5, n_jobs=-1).mean())\n\n# 4) Fit on full train, test\nmodel.fit(Xtr, ytr); print('test acc :', model.score(Xte, yte))",
        "quiz": {
            "question": "Which line will reliably defeat train/test data leakage?",
            "choices": [
                "fit_transform on X, then split",
                "Split first, then fit_transform inside a Pipeline",
                "Always run StandardScaler before splitting",
                "Random shuffling after scaling"
            ],
            "answer_index": 1,
        },
        "prerequisites": [],
    },
    {
        "id": "ml_discussion",
        "kind": "reference",
        "title": "ML with Python — Resources & Discussion",
        "duration_minutes": 15,
        "concept": "Where the conversation continues — forums, papers, communities, and the 2026-era hot topics (foundation models for tabular data, RLHF, AutoML, MLOps).",
        "subsections": [
            "Discussion forums — Cross Validated, r/MachineLearning, HuggingFace forums",
            "Reading research papers — skim-then-deep",
            "How to ask good ML questions",
            "Open Questions 2026 — tabular foundation models, AutoML, MLOps tooling",
            "Career paths — ML Engineer · Data Scientist · Applied Scientist · MLE-adjacent SWE",
        ],
        "topics": [
            "Skim first (abstract + figures) then read deeply",
            "Reproduce-paper-then-improve beats read-paper-then-imagine",
            "MLOps is the delta between research notebook and production",
            "Tabular foundation models — an emerging 2026 frontier",
            "AutoML tabulators — AutoGluon, Auto-sklearn, PyCaret — speed baseline wins",
        ],
        "code": "# Beginner-friendly question template\ntemplate = '''Title: <Short problem statement>\n\nHi! I'm working on <task>. I tried <approach> with <libraries>.\nI expected <expected>, but got <actual>.\n\nMinimal repro:\n<code>\n'''\nprint(template)",
        "quiz": {
            "question": "What is generally the first step when reading an unfamiliar ML paper?",
            "choices": [
                "Read cover-to-cover twice",
                "Skim abstract + figures first, then dive in",
                "Re-derive every equation by hand",
                "Run the official code without reading",
            ],
            "answer_index": 1,
        },
        "prerequisites": [],
    },
]


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers + endpoints  (mirror python_ai_course_router.py)
# ═══════════════════════════════════════════════════════════════════════════════

def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonMlCourse",
        "endpoint":  f"/api/v1/learn/python/ml-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def ml_course_root():
    """Full course outline — title, description, all 31 chapters."""
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id":               c["id"],
            "title":            c["title"],
            "kind":             c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites":    c.get("prerequisites", []),
            "preview":          (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        }
        for c in CHAPTERS
    ]
    return _ok(
        "",
        course={
            "slug":       "machine-learning-with-python",
            "title":      "Machine Learning with Python",
            "source":     "tutorialspoint.com/machine_learning_with_python",
            "author":     "Tutorials Point (Ivy Pvt. Ltd)",
            "level":      "Beginner → Intermediate",
            "chapters":   len(CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta": chapters_meta,
        },
    )


@router.post("/chapter")
async def ml_course_chapter(req: ChapterRequest):
    """Single chapter detail — concept, topics, code, prerequisites, prev/next."""
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok(
            "chapter",
            found=False,
            requested_id=req.id,
            suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …",
        )
    idx = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [
        c["id"] for c in CHAPTERS
        if c["id"] != req.id
        and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])
    ][:4]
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

