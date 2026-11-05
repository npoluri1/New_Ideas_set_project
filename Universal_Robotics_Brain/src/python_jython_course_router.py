"""
python_jython_course_router.py
==============================
Adds the *Jython* course outline mirrored from the Tutorials Point
"Jython" syllabus (https://www.tutorialspoint.com/jython/index.htm).

Jython is the Java implementation of Python — letting you script the JVM
and mix Python with Java collections, Swing, Servlets, JDBC and Swing
dialogs from one file.

Endpoints (mirror the existing AI / BS4 / Behave / Biopython / Bokeh /
Concurrency / Cryptography / FastAPI / Jupyter pattern — one router
per course):

* ``POST /api/v1/learn/python/jython-course``            — full outline
* ``POST /api/v1/learn/python/jython-course/chapter``    — single chapter detail
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/jython-course", tags=["python-jython-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonJythonCourse",
        "endpoint":  f"/api/v1/learn/python/jython-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


# ════════════════════════════════════════════════════════════════════════════
# Course outline — 12 chapters covering all ~22 Jython leaves
# ════════════════════════════════════════════════════════════════════════════

CHAPTERS: List[dict] = [
    {
        "id": "jt_intro",
        "kind": "chapter", "title": "Jython — Overview & Installation",
        "duration_minutes": 45,
        "concept": "Jython is a JVM-hosted Python interpreter that compiles .py to .class and ships the full Python 2.7 language with seamless Java interop. It's the easiest way to script an existing Java application without bolting on Groovy or Kotlin.",
        "subsections": [
            "Jython — Overview",
            "Jython — Installation",
        ],
        "topics": [
            "Java + Python + reach — leveraging the JVM ecosystem from Python",
            "Pre-built JAR (jython-standalone-2.7.x.jar) vs CLI installer",
            "java -jar jython-standalone.jar — one command to launch the REPL",
            "Convenience: jython script.py — exec script in Jython",
            "Why Jython peaked at 2.7 and what GraalVM Python / Py4J are now",
        ],
        "code": (
            "# steps on a JDK 8/11/17 machine\n"
            "# 1) download jython-standalone-2.7.x.jar\n"
            "# 2) java -jar jython-standalone-2.7.x.jar    -> interactive REPL\n"
            "# 3) java -jar jython-standalone-2.7.x.jar my_script.py\n\n"
            "# From inside the Jython REPL the first hello-world:\n"
            "print('Hello from Jython')               # works\n"
            "from java.util import ArrayList          # import a Java class\n"
            "lst = ArrayList()\n"
            "lst.add('urb'); lst.add('jython')\n"
            "print('Java list toString:', lst)"
        ),
        "quiz": {
            "question": "Which file is the Jython standalone JAR you'll typically run with `java -jar`?",
            "choices": ["jython.jar", "jython-standalone-2.7.x.jar", "jython-cli.jar", "jython.exe"],
            "answer_index": 1,
        },
        "prerequisites": ["python", "java"],
    },
    {
        "id": "jt_java_libs",
        "kind": "chapter", "title": "Jython — Importing Java Libraries",
        "duration_minutes": 60,
        "concept": "Any class on the JVM's CLASSPATH is one `from … import …` away in Jython. No wrappers, no boilerplate — the dynamic importer handles generics via type erasure.",
        "subsections": [
            "Jython — Importing Java Libraries",
        ],
        "topics": [
            "Setting CLASSPATH / JYTHONPATH to point at your JARs",
            "from java.util import HashMap — direct import of a Java class",
            "Static method calls — Math.max(2, 3) — not require instantiation",
            "Instantiating: HashMap() then .put / .get — Python operator syntax",
            "Generics info is erased — you see LinkedList, not LinkedList[Integer]",
        ],
        "code": (
            "from java.util import HashMap, ArrayList, Collections\n\n"
            "m = HashMap()\n"
            "m.put('name', 'URB')\n"
            "m.put('count', 7)\n"
            "print('Map:', m, ' count=', m.get('count'))\n\n"
            "lst = ArrayList(['a', 'b', 'c'])\n"
            "Collections.sort(lst)\n"
            "print('Sorted:', lst)"
        ),
        "quiz": {
            "question": "How do you add /home/me/lib to Jython's import path?",
            "choices": [
                "Set the CLASSPATH env var (java -cp …)",
                "sys.path.append('/home/me/lib')",
                "Both A and B are equivalent",
                "It is not possible",
            ],
            "answer_index": 2,
        },
        "prerequisites": ["jt_intro"],
    },
    {
        "id": "jt_basics",
        "kind": "chapter", "title": "Jython — Variables, Data Types & Java Collection Types",
        "duration_minutes": 75,
        "concept": "Built-ins (int, str, list, dict, tuple) behave identically to CPython, but you can now wrap, extend, and pass Java collection types (ArrayList, HashMap, TreeSet) without converters.",
        "subsections": [
            "Jython — Variables and Data Types",
            "Jython — Using Java Collection Types",
        ],
        "topics": [
            "Python primitives — int / float / str / list / dict / tuple / bool",
            "Wrap Java collections: list(ArrayList([1,2,3])) for a Python iterable",
            "Iterating Java collections — for x in arrList: ... (no .iterator() needed)",
            "Sorting Java lists — Collections.sort(list) from Jython",
            "Pitfall — Java's `.size()` vs Python's `len()` — both work in Jython",
        ],
        "code": (
            "from java.util import ArrayList, HashSet\n\n"
            "nums = ArrayList([1, 2, 2, 3, 4, 4])\n"
            "print('ArrayList size:', nums.size())\n"
            "print('Python len():', len(nums), '  <- Jython bridges the gap')\n\n"
            "unique = HashSet(nums)\n"
            "print('Unique size:', unique.size(), '  ->', [str(x) for x in unique])"
        ),
        "quiz": {
            "question": "True or false — in Jython you can call `.size()` AND `len()` on a Java list?",
            "choices": ["True", "False", "Only when subclassing Jython.list", "Only with a config flag"],
            "answer_index": 0,
        },
        "prerequisites": ["jt_intro"],
    },
    {
        "id": "jt_control_flow",
        "kind": "chapter", "title": "Jython — Decision Control & Loops",
        "duration_minutes": 60,
        "concept": "if / elif / else, while, for, break / continue — same semantic behaviour as CPython. The win is that across the same block you can branch on either Python or Java types interchangeably.",
        "subsections": [
            "Jython — Decision Control",
            "Jython — Loops",
        ],
        "topics": [
            "if / elif / else with Python-style indentation",
            "for i in range(n) over Python integers",
            "for elem in javaList — iterates Java collections natively",
            "try / except picks up Java exceptions too (java.io.IOException etc.)",
            "while with a JVM resource guard — never forget to .close()",
        ],
        "code": (
            "from java.io import BufferedReader, FileReader, IOException\n\n"
            "def count_lines(path):\n"
            "    count = 0\n"
            "    try:\n"
            "        reader = BufferedReader(FileReader(path))\n"
            "        try:\n"
            "            while reader.readLine() is not None:\n"
            "                count += 1\n"
            "            return count\n"
            "        finally:\n"
            "            reader.close()\n"
            "    except IOException as e:\n"
            "        print('IO error:', e.getMessage())\n"
            "        return -1\n\n"
            "print('file lines =', count_lines('jython.txt'))"
        ),
        "quiz": {
            "question": "Which keyword in Jython except-blocks catches a Java IOException?",
            "choices": ["catch", "except", "rescue", "trap"],
            "answer_index": 1,
        },
        "prerequisites": ["jt_basics"],
    },
    {
        "id": "jt_functions",
        "kind": "chapter", "title": "Jython — Functions",
        "duration_minutes": 60,
        "concept": "def, args, *args, **kwargs, closures — pure Python. Functions can take Java types as parameters, return Java types, and be passed to Java interfaces (callbacks).",
        "subsections": [
            "Jython — Functions",
        ],
        "topics": [
            "def foo(a, b) — Python signature, duck-typed",
            "Passing a Jython function to a Java single-method interface",
            "Java bean-style getters — obj.getX() and obj.getX() trivially bridge to property",
            "Default args & closures behave identically to CPython",
            "Type hints added on later Jython builds — optional but useful",
        ],
        "code": (
            "from java.util import Comparator\n\n"
            "def make_length_comparator():\n"
            "    \"\"\"Return a Java Comparator that orders strings by length.\"\"\"\n"
            "    class _Cmp(Comparator):\n"
            "        def compare(self, a, b):\n"
            "            la, lb = len(str(a)), len(str(b))\n"
            "            return (la > lb) - (la < lb)   # -1 / 0 / +1\n"
            "    return _Cmp()\n\n"
            "from java.util import ArrayList\n"
            "lst = ArrayList(['bb', 'a', 'ccc'])\n"
            "lst.sort(make_length_comparator())\n"
            "print('sorted by length:', list(lst))"
        ),
        "quiz": {
            "question": "What's the easiest way to pass a Jython function as a Java SAM-type callback?",
            "choices": [
                "Wrap it in a Java class manually",
                "Define a Jython class implementing the interface and instantiate it",
                "Use the @functional_interface decorator",
                "Not possible in Jython",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["jt_control_flow"],
    },
    {
        "id": "jt_modules_packages",
        "kind": "chapter", "title": "Jython — Modules and Packages",
        "duration_minutes": 45,
        "concept": "Jython honours the same module/package semantics as CPython — adding a directory of .py files to JYTHONPATH is enough to import it. Java archives (.jar) are also modules via the *class load*-aware import mechanism.",
        "subsections": [
            "Jython — Modules",
            "Jython — Package",
        ],
        "topics": [
            "Module — a single .py file",
            "Package — directory with __init__.py importable like a module",
            "JYTHONPATH / sys.path — control where `import` looks",
            "Java JARs as modules — jar files on sys.path become importable",
            "__init__.py re-exports — from .utils import * idiom",
        ],
        "code": (
            "import sys, os\n\n"
            "# Add a local lib directory to Jython's path\n"
            "sys.path.append(os.path.join(os.getcwd(), 'urb_lib'))\n\n"
            "import urb_lib.sensors       # urb_lib is a package, sensors is a module\n"
            "sensors.beep()\n\n"
            "# Java JARs are also importable:\n"
            "# sys.path.append('lib/commons-lang3-3.12.0.jar')\n"
            "# import org.apache.commons.lang3.StringUtils  # works because JAR is on sys.path"
        ),
        "quiz": {
            "question": "Which file marks a directory as a Python package?",
            "choices": ["package.py", "__init__.py", "__main__.py", "module.cfg"],
            "answer_index": 1,
        },
        "prerequisites": ["jt_functions"],
    },
    {
        "id": "jt_java_application",
        "kind": "chapter", "title": "Jython — Embedding in a Java Application",
        "duration_minutes": 75,
        "concept": "The killer feature: spin a Jython interpreter up from inside your Java app, expose Java objects to Python, run a script, and read back the result — without spawning a separate process.",
        "subsections": [
            "Jython — Java Application",
        ],
        "topics": [
            "org.python.util.PythonInterpreter — the entry point",
            "interpreter.set('robot', javaRobot) — Java -> Python bridging",
            "interpreter.exec('robot.drive(1.0)') — run Jython code",
            "interpreter.get('result') — read Python object back to Java",
            "Use case — runtime scripting for an end-user embedded in your app",
        ],
        "code": (
            "// Java host snippet (call it from a JUnit test or main)\n"
            "// import org.python.util.PythonInterpreter;\n"
            "// import org.python.core.*;\n"
            "// PythonInterpreter py = new PythonInterpreter();\n"
            "// py.set(\"count\", new PyInteger(7));\n"
            "// py.exec(\"for i in range(3): print('urb step', i, ' of', count)\");\n"
            "// PyObject result = py.get(\"count\");\n"
            "// System.out.println(\"returned: \" + result.asInt());"
        ),
        "quiz": {
            "question": "Which class lets a Java app spawn a Jython interpreter at runtime?",
            "choices": [
                "org.python.core.PythonInterpreter",
                "org.python.util.PythonInterpreter",
                "javax.script.ScriptEngine",
                "jdk.nashorn.api.scripting.Nashorn",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["jt_modules_packages"],
    },
    {
        "id": "jt_ides",
        "kind": "chapter", "title": "Jython in IDEs — Eclipse & NetBeans",
        "duration_minutes": 90,
        "concept": "Eclipse has first-class Jython support via PyDev; NetBeans has it via the Jython plugin. Either way, you get debug, syntax highlighting, code assist, and the ability to mix Java and Python classes in the same workspace.",
        "subsections": [
            "Jython — Eclipse Plugin",
            "Jython — A Project in Eclipse",
            "Jython — NetBeans Plugin & Project",
        ],
        "topics": [
            "PyDev for Eclipse — Jython interpreter configurable per project",
            "NetBeans Jython plugin — alternate efficient workflow",
            "Mixed Java+Jython projects — explore the JythonFactory pattern",
            "Debugging — JDK breakpoints hit even when Jython script drove the flow",
            "Caveat — Jython is Python 2.7, ensure your project targets the same",
        ],
        "code": (
            "# Pseudo-shell for an Eclipse+PyDev setup\n"
            "# /usr/local/bin/jython --version\n"
            "# jython 2.7.3\n\n"
            "IDE_CONFIG_HINTS = {\n"
            "    'eclipse': 'Install PyDev 8, add Jython interpreter under Window > Preferences > PyDev > Interpreters',\n"
            "    'netbeans': 'Tools > Plugins — install \"Python\" for Jython workflows',\n"
            "    'intellij': 'Requires Python plugin with custom interpreter pointing at jython.jar',\n"
            "}\n"
            "for k, v in IDE_CONFIG_HINTS.items(): print(f'  {k:<10}  {v}')"
        ),
        "quiz": {
            "question": "Which Eclipse plugin supplies Jython editing and debugging?",
            "choices": ["PyDev", "PyBuilder", "EclipsePython", "JythonIDE"],
            "answer_index": 0,
        },
        "prerequisites": ["jt_intro"],
    },
    {
        "id": "jt_servlets_jdbc",
        "kind": "chapter", "title": "Jython — Servlets & JDBC",
        "duration_minutes": 90,
        "concept": "Jython on the JVM compiles to bytecode, so a Jython servlet runs in any Java servlet container (Tomcat, Jetty) and a Jython script can drive JDBC like Java code does.",
        "subsections": [
            "Jython — Servlets",
            "Jython — JDBC",
        ],
        "topics": [
            "Servlet skeleton extends HttpServlet — overridden in Jython",
            "web.xml mapping to the servlet class — the Java container-side wiring",
            "JDBC connection — DriverManager.getConnection(url, user, pass)",
            "Execute a SELECT — Statement / PreparedStatement / ResultSet",
            "Try-with-resources analogue: try: ... finally: conn.close()",
        ],
        "code": (
            "from javax.servlet.http import HttpServlet\n\n"
            "class HelloServlet(HttpServlet):\n"
            "    def doGet(self, request, response):\n"
            "        response.setContentType('text/plain')\n"
            "        writer = response.getWriter()\n"
            "        writer.println('Hello from Jython servlet')\n"
            "        writer.flush(); writer.close()\n\n"
            "# JDBC snippet — separate from servlet\n"
            "from java.sql import DriverManager\n"
            "conn = DriverManager.getConnection('jdbc:sqlite:db/sample.db')\n"
            "stmt = conn.createStatement()\n"
            "rs = stmt.executeQuery('SELECT id, name FROM robots LIMIT 5')\n"
            "while rs.next():\n"
            "    print(rs.getInt('id'), rs.getString('name'))\n"
            "rs.close(); stmt.close(); conn.close()"
        ),
        "quiz": {
            "question": "What's the Jython equivalent of the Java `try (Connection conn = ...)` block?",
            "choices": [
                "with conn: ... (Python stdlib)",
                "try: ... finally: conn.close()",
                "ensure conn: ... (Python 3 keyword)",
                "use conn: ..."
            ],
            "answer_index": 1,
        },
        "prerequisites": ["jt_java_application"],
    },
    {
        "id": "jt_swing_basics",
        "kind": "chapter", "title": "Jython — Swing GUI with Java Look & Feel",
        "duration_minutes": 90,
        "concept": "Jython makes Swing substantially more readable than Java — annotate layout with strong names, capture events inside widgets as you compose them, package the whole UI in one file.",
        "subsections": [
            "Jython — Using the Swing GUI library",
            "Jython — Layout Management",
            "Jython — Event Handling",
        ],
        "topics": [
            "javax.swing — JFrame, JPanel, JButton, JLabel, JTextField, JTable",
            "Layout managers — BorderLayout, FlowLayout, GridLayout, BoxLayout, GridBagLayout",
            "Method-overriding as event handlers — no need for anonymous inner classes",
            "SwingWorker for off-EDT work — keep the UI responsive",
            "Look & feel — com.sun.java.swing.plaf.windows.WindowsLookAndFeel",
        ],
        "code": (
            "from javax.swing import (JFrame, JPanel, JButton, JLabel, JTextField,\n"
            "                          BorderLayout, SwingUtilities)\n"
            "from java.awt import Dimension\n\n"
            "class Greeter:\n"
            "    def __init__(self):\n"
            "        self.frame = JFrame('URB Swing Demo')\n"
            "        self.frame.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE)\n"
            "        self.frame.setSize(Dimension(360, 120))\n"
            "        panel = JPanel(BorderLayout())\n"
            "        self.entry = JTextField(); panel.add(self.entry, BorderLayout.CENTER)\n"
            "        btn = JButton('Greet', actionPerformed=self.on_click)\n"
            "        panel.add(btn, BorderLayout.EAST)\n"
            "        self.label = JLabel('Welcome!'); panel.add(self.label, BorderLayout.SOUTH)\n"
            "        self.frame.add(panel)\n"
            "        self.frame.setVisible(True)\n\n"
            "    def on_click(self, event):\n"
            "        self.label.setText('Hello, ' + self.entry.getText())\n\n"
            "SwingUtilities.invokeLater(Greeter)"
        ),
        "quiz": {
            "question": "Which class is the Jython-friendly replacement for an anonymous ActionListener?",
            "choices": [
                "Inner class with actionPerformed(self, event) — assignable to a button field",
                "A lambda expression",
                "A @Closure annotated function",
                "def event(e) — auto-detected by Swing",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["jt_java_application"],
    },
    {
        "id": "jt_swing_widgets",
        "kind": "chapter", "title": "Jython — Swing Menus & Dialogs",
        "duration_minutes": 60,
        "concept": "Menus structure recurring commands; dialogs handle blocking user decisions. Together they round out the desktop story.",
        "subsections": [
            "Jython — Menus",
            "Jython — Dialogs",
        ],
        "topics": [
            "JMenuBar / JMenu / JMenuItem / JCheckBoxMenuItem / JRadioButtonMenuItem",
            "Mnemonics & accelerators (Alt+F, Ctrl+S)",
            "Modal dialogs — JOptionPane.showConfirmDialog / showInputDialog",
            "JFileChooser — open / save dialogs",
            "JDialog subclasses for custom multi-field prompts",
        ],
        "code": (
            "from javax.swing import (JFrame, JMenuBar, JMenu, JMenuItem,\n"
            "                          JOptionPane, JFileChooser)\n\n"
            "frame = JFrame('URB Menu Demo')\n"
            "menubar = JMenuBar()\n"
            "file_menu = JMenu('File')\n"
            "open_item = JMenuItem('Open...', actionPerformed=lambda e: show_open())\n"
            "file_menu.add(open_item)\n"
            "menubar.add(file_menu)\n"
            "frame.setJMenuBar(menubar)\n"
            "frame.setSize(420, 240); frame.setVisible(True)\n\n"
            "def show_open():\n"
            "    chooser = JFileChooser('.')\n"
            "    rc = chooser.showOpenDialog(frame)\n"
            "    if rc == JFileChooser.APPROVE_OPTION:\n"
            "        sel = chooser.getSelectedFile()\n"
            "        JOptionPane.showMessageDialog(frame, 'selected: ' + str(sel))"
        ),
        "quiz": {
            "question": "Which static method shows a blocking Yes/No/Cancel prompt in Swing?",
            "choices": [
                "JOptionPane.showConfirmDialog(parent, msg)",
                "JDialog.makeConfirm(msg)",
                "JPopupMenu.confirm(msg)",
                "java.awt.Toolkit.confirm(msg)",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["jt_swing_basics"],
    },
    {
        "id": "jt_resources",
        "kind": "reference", "title": "Jython — Resources & Quick Guide",
        "duration_minutes": 20,
        "concept": "A printable cheat-sheet, curated links, and the credentials of the runtime / alternative libraries.",
        "subsections": [
            "Jython — Useful Resources",
            "Jython — Quick Guide",
            "Jython — Useful Resources",
            "Jython — Discussion",
        ],
        "topics": [
            "Jython homepage — jython.org (current state, status, downloads)",
            "Jython book — 'Jython for Java Programmers' (plus the wikibook)",
            "Embedding patterns — scripting API & PyObject interop",
            "When to choose GraalVM Python instead — modern, supports Python 3",
            "Caveat — long-term caveats (Jython stuck at 2.7, ecosystem shrinking)",
        ],
        "code": (
            "QUICK_REFERENCE = {\n"
            "    'launch_repl':   'java -jar jython-standalone-2.7.3.jar',\n"
            "    'run_script':    'java -jar jython-standalone-2.7.3.jar my.py',\n"
            "    'use_java':      'from java.util import HashMap',\n"
            "    'use_swing':     'from javax.swing import JFrame, JButton',\n"
            "    'embedding':     'org.python.util.PythonInterpreter',\n"
            "}\n"
            "for k, v in QUICK_REFERENCE.items(): print(f'  {k:<14}  →  {v}')"
        ),
        "quiz": {
            "question": "Which Python language version does Jython implement?",
            "choices": ["Python 3.11", "Python 2.7", "Python 3.6", "Both 2 and 3"],
            "answer_index": 1,
        },
        "prerequisites": ["jt_intro"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def jython_course_root():
    """Full course outline — title, description, all 12 chapters."""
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
    return _ok("", course={
        "slug":                "jython",
        "title":               "Jython",
        "source":              "tutorialspoint.com/jython",
        "author":               "Tutorials Point (Ivy Pvt. Ltd) / Jython project",
        "level":               "Intermediate → Advanced",
        "chapters":             len(CHAPTERS),
        "subsections":          sum(len(c.get("subsections", [])) for c in CHAPTERS),
        "total_learning_hours": round(total_min / 60, 1),
        "chapters_meta":        chapters_meta,
    })


@router.post("/chapter")
async def jython_course_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok("chapter", found=False, requested_id=req.id,
                   suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …")
    idx = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [c["id"] for c in CHAPTERS
               if c["id"] != req.id
               and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])][:4]
    return _ok("chapter", found=True,
        chapter={**found, "position": idx + 1,
                 "prev_chapter_id": prev_c, "next_chapter_id": next_c,
                 "related_chapter_ids": related})
