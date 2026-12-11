"""Short, clearly labelled sample lectures for trying the app without API calls."""
from datetime import date

from . import db

DEMO_LECTURES = [
    {
        "subject": "Computer Networks",
        "topic": "TCP vs UDP",
        "syllabus": "Transport layer protocols. TCP connection setup, reliable delivery, ordering, and flow control. UDP datagrams, low overhead, and common real-time use cases.",
        "transcript": (
            "TCP is a connection-oriented transport protocol. It uses acknowledgements and "
            "retransmissions to provide reliable, ordered delivery. UDP sends independent "
            "datagrams with lower overhead and does not guarantee delivery or ordering. "
            "Applications such as live voice and video may prefer UDP because low delay "
            "can matter more than retransmitting every packet."
        ),
        "notes": (
            "## TCP vs UDP\n"
            "- TCP establishes a connection and provides reliable, ordered delivery.\n"
            "- UDP sends datagrams with lower overhead but no delivery or ordering guarantee.\n"
            "- Real-time voice and video can prefer UDP when low delay is important."
        ),
        "question": "Which protocol provides reliable, ordered delivery?",
        "options": ["UDP", "TCP", "IP", "DNS"],
        "answer": 1,
        "explanation": "TCP uses acknowledgements and retransmissions to provide reliable, ordered delivery.",
        "front": "Which transport protocol provides reliable, ordered delivery?",
        "back": "TCP.",
    },
    {
        "subject": "Theory of Computation",
        "topic": "Finite Automata",
        "syllabus": "Finite automata, states, transitions, start and accepting states, regular languages, and regular expressions.",
        "transcript": (
            "A finite automaton has a finite set of states and reads an input string one "
            "symbol at a time. Its transition function chooses the next state for each "
            "symbol. The machine accepts the string when it finishes in an accepting state. "
            "Finite automata recognize regular languages."
        ),
        "notes": (
            "## Finite Automata\n"
            "- A finite automaton reads symbols and changes state using a transition function.\n"
            "- A string is accepted when the machine ends in an accepting state.\n"
            "- Finite automata recognize regular languages."
        ),
        "question": "When does a finite automaton accept an input string?",
        "options": [
            "When it reads no symbols",
            "When it ends in an accepting state",
            "When it visits every state",
            "When it has no transitions",
        ],
        "answer": 1,
        "explanation": "Acceptance is determined by the state reached after reading the input.",
        "front": "What kind of languages do finite automata recognize?",
        "back": "Regular languages.",
    },
    {
        "subject": "Software Engineering Practices (SEP)",
        "topic": "Software Development Life Cycle",
        "syllabus": "Software lifecycle phases: requirements, design, implementation, testing, deployment, and maintenance. Version control, code review, and iterative development.",
        "transcript": (
            "A software development life cycle organizes work into requirements, design, "
            "implementation, testing, deployment, and maintenance. Teams use version control "
            "to track changes and collaborate. Code review helps find defects and share "
            "knowledge before changes are merged. Iterative delivery allows feedback to "
            "improve the next version."
        ),
        "notes": (
            "## Software Development Life Cycle\n"
            "- Typical phases are requirements, design, implementation, testing, deployment, and maintenance.\n"
            "- Version control tracks changes and supports collaboration.\n"
            "- Code review finds defects and spreads knowledge; iteration incorporates feedback."
        ),
        "question": "Which practice helps teams inspect changes before merging?",
        "options": ["Code review", "Data normalization", "Packet routing", "Sampling"],
        "answer": 0,
        "explanation": "Code review lets teammates inspect proposed changes before they are merged.",
        "front": "Name two software engineering practices that improve collaboration.",
        "back": "Version control and code review.",
    },
    {
        "subject": "Data Visualization",
        "topic": "Choosing a Chart",
        "syllabus": "Visual encoding, chart selection, comparisons, trends over time, distributions, labels, accessibility, and misleading scales.",
        "transcript": (
            "A chart should match the question being asked. Bar charts are useful for comparing "
            "categories, while line charts make change over time easier to see. Clear labels "
            "and units help readers interpret values. A truncated axis can exaggerate small "
            "differences, so scales should be chosen carefully."
        ),
        "notes": (
            "## Choosing a Chart\n"
            "- Use bar charts to compare categories and line charts to show change over time.\n"
            "- Add clear labels and units.\n"
            "- Check axis scales so the visualization does not exaggerate differences."
        ),
        "question": "Which chart is commonly used to show change over time?",
        "options": ["Line chart", "Pie chart", "Word cloud", "Network graph"],
        "answer": 0,
        "explanation": "A line chart makes trends over an ordered time axis easy to see.",
        "front": "What can a truncated axis do?",
        "back": "It can exaggerate small differences between values.",
    },
    {
        "subject": "Artificial Intelligence",
        "topic": "Search Algorithms and Heuristics",
        "syllabus": "State-space search, initial and goal states, path cost, breadth-first search, depth-first search, and heuristic-guided search.",
        "transcript": (
            "A search problem describes an initial state, possible actions, and a goal test. "
            "Breadth-first search explores states by depth. A heuristic estimates how close "
            "a state is to the goal and can guide the search toward promising choices. "
            "A heuristic is an estimate, so its quality affects how useful the guidance is."
        ),
        "notes": (
            "## Search and Heuristics\n"
            "- A search problem has an initial state, actions, and a goal test.\n"
            "- Breadth-first search explores by depth.\n"
            "- A heuristic estimates closeness to the goal and guides exploration."
        ),
        "question": "What does a heuristic estimate in a search problem?",
        "options": [
            "The number of program files",
            "How close a state is to the goal",
            "The network bandwidth",
            "The size of the training set",
        ],
        "answer": 1,
        "explanation": "A heuristic estimates progress or cost toward reaching the goal.",
        "front": "What is the purpose of a heuristic?",
        "back": "To estimate closeness or cost to the goal and guide search.",
    },
    {
        "subject": "Research Methodology",
        "topic": "Research Questions and Hypotheses",
        "syllabus": "Research questions, objectives, hypotheses, variables, literature review, sampling, and evidence-based conclusions.",
        "transcript": (
            "A research question states what a study aims to investigate. A hypothesis is a "
            "testable prediction about a relationship or outcome. Researchers identify the "
            "variables they will observe and choose a method for collecting evidence. "
            "Conclusions should reflect the evidence and the limitations of the study."
        ),
        "notes": (
            "## Research Questions and Hypotheses\n"
            "- A research question defines what the study investigates.\n"
            "- A hypothesis is a testable prediction.\n"
            "- Conclusions should match the evidence and acknowledge study limitations."
        ),
        "question": "What is a hypothesis?",
        "options": [
            "A testable prediction",
            "A list of references",
            "A data visualization",
            "A software release",
        ],
        "answer": 0,
        "explanation": "A hypothesis is a prediction that can be examined using evidence.",
        "front": "What should a research conclusion reflect?",
        "back": "The evidence collected and the limitations of the study.",
    },
    {
        "subject": "Environmental Studies",
        "topic": "Ecosystems and Biodiversity",
        "syllabus": "Ecosystems, producers, consumers, decomposers, food webs, biodiversity, habitat conservation, and human impacts.",
        "transcript": (
            "An ecosystem includes living organisms and the non-living environment with "
            "which they interact. Producers capture energy, consumers obtain energy by "
            "eating other organisms, and decomposers break down dead material. Biodiversity "
            "describes the variety of life. Protecting habitats can support species and "
            "ecosystem stability."
        ),
        "notes": (
            "## Ecosystems and Biodiversity\n"
            "- Ecosystems connect organisms with their non-living environment.\n"
            "- Producers, consumers, and decomposers have different roles in energy flow.\n"
            "- Biodiversity is the variety of life; habitat protection can support it."
        ),
        "question": "What role do decomposers play in an ecosystem?",
        "options": [
            "They break down dead material",
            "They create sunlight",
            "They stop energy flow",
            "They form cloud cover",
        ],
        "answer": 0,
        "explanation": "Decomposers break down dead material in the ecosystem.",
        "front": "What does biodiversity describe?",
        "back": "The variety of life.",
    },
]


def load_demo_data() -> tuple[int, int]:
    existing = db.list_lectures()
    existing_demo_subjects = {
        lecture["subject"] for lecture in existing if lecture["is_demo"]
    }
    syllabus_rows = db.list_syllabus()
    existing_syllabus_titles = {
        (document["subject"], document["title"]) for document in syllabus_rows
    }
    today = date.today().isoformat()
    lecture_count = 0
    syllabus_count = 0

    for sample in DEMO_LECTURES:
        if sample["subject"] not in existing_demo_subjects:
            quiz = [
                {
                    "type": "mcq",
                    "question": sample["question"],
                    "options": sample["options"],
                    "answer": sample["answer"],
                    "explanation": sample["explanation"],
                }
            ]
            transcript = sample["transcript"]
            db.save_lecture(
                {
                    "subject": sample["subject"],
                    "topic": sample["topic"],
                    "teacher": "LECVYN sample",
                    "lecture_date": today,
                    "language": "English",
                    "transcript": transcript,
                    "chunks": [
                        {
                            "id": 0,
                            "start": 0.0,
                            "end": 45.0,
                            "text": transcript,
                            "score": 0.96,
                            "on_topic": True,
                            "boundary": False,
                        }
                    ],
                    "notes": sample["notes"],
                    "quiz": quiz,
                    "flashcards": [{"front": sample["front"], "back": sample["back"]}],
                    "is_demo": True,
                }
            )
            existing_demo_subjects.add(sample["subject"])
            lecture_count += 1

        title = f'Sample syllabus — {sample["subject"]}'
        if (sample["subject"], title) not in existing_syllabus_titles:
            db.save_syllabus(sample["subject"], title, sample["syllabus"])
            existing_syllabus_titles.add((sample["subject"], title))
            syllabus_count += 1

    return lecture_count, syllabus_count
