import sqlite3

db = sqlite3.connect("database.db")

# ── STUDENTS TABLE ──────────────────────────────
db.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        name     TEXT NOT NULL,
        roll     TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
""")

# ── TEACHERS TABLE ──────────────────────────────
db.execute("""
    CREATE TABLE IF NOT EXISTS teachers (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        name     TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
""")

# ── ADMIN TABLE ─────────────────────────────────
db.execute("""
    CREATE TABLE IF NOT EXISTS admin (
        username TEXT PRIMARY KEY,
        password TEXT NOT NULL
    )
""")

# ── TIMETABLE TABLE ──────────────────────────────
db.execute("""
    CREATE TABLE IF NOT EXISTS timetable (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        day          TEXT NOT NULL,
        lecture_no   INTEGER NOT NULL,
        teacher_name TEXT NOT NULL,
        subject      TEXT NOT NULL
    )
""")

# ── ATTENDANCE TABLE ─────────────────────────────
db.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        roll        TEXT NOT NULL,
        date        TEXT NOT NULL,
        lecture_no  INTEGER NOT NULL,
        status      TEXT NOT NULL,
        teacher     TEXT NOT NULL
    )
""")

# STUDENT REQUESTS TABLE
db.execute("""
    CREATE TABLE IF NOT EXISTS student_requests (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        roll           TEXT NOT NULL,
        name           TEXT NOT NULL,
        type           TEXT NOT NULL,
        date           TEXT NOT NULL,
        lecture_nos    TEXT NOT NULL,
        reason         TEXT NOT NULL,
        status         TEXT NOT NULL DEFAULT 'pending',
        teacher_remark TEXT,
        created_at     TEXT NOT NULL
    )
""")

# ── ADD ADMIN ────────────────────────────────────
db.execute("INSERT OR IGNORE INTO admin VALUES ('admin123', 'psit123')")

# ── ADD TEACHERS ─────────────────────────────────
teachers = [
    ('Swati Gupta',        'swati',   'swati123'),
    ('Agraj Tripathi',     'agraj',   'agraj123'),
    ('Hemlata Pant',       'hemlata', 'hemlata123'),
    ('Manish Kumar Dixit', 'manish',  'manish123'),
    ('Amir Khan',          'amir',    'amir123'),
    ('Shubham Verma',      'shubham', 'shubham123'),
    ('Amit Sharma',        'amit',    'amit123'),
    ('Manish Tiwari',      'manisht', 'manisht123'),
]
for t in teachers:
    db.execute("INSERT OR IGNORE INTO teachers (name, username, password) VALUES (?,?,?)", t)

# ── ADD TIMETABLE ────────────────────────────────
timetable = [
    # MONDAY
    ('Monday', 1, 'Swati Gupta',        'CS-201'),
    ('Monday', 2, 'Agraj Tripathi',     'BS-203'),
    ('Monday', 3, 'Hemlata Pant',       'CS-202'),
    ('Monday', 4, 'Manish Kumar Dixit', 'EC-201'),
    ('Monday', 5, 'Agraj Tripathi',     'TT-HD-2'),
    ('Monday', 6, 'Agraj Tripathi',     'BS-203'),
    ('Monday', 7, 'Manish Kumar Dixit', 'EC-201'),
    ('Monday', 8, 'Manish Tiwari',      'BS-202'),

    # TUESDAY
    ('Tuesday', 1, 'Manish Tiwari',      'BS-202'),
    ('Tuesday', 2, 'Swati Gupta',        'CS-201'),
    ('Tuesday', 3, 'Agraj Tripathi',     'BS-203'),
    ('Tuesday', 4, 'Manish Kumar Dixit', 'EC-201'),
    ('Tuesday', 5, 'Hemlata Pant',       'CS-252'),
    ('Tuesday', 6, 'Hemlata Pant',       'CS-252'),
    ('Tuesday', 7, 'Manish Kumar Dixit', 'EC-201'),
    ('Tuesday', 8, 'Amir Khan',          'ES-251'),

    # WEDNESDAY
    ('Wednesday', 1, 'Manish Kumar Dixit', 'EC-201'),
    ('Wednesday', 2, 'Hemlata Pant',       'CS-202'),
    ('Wednesday', 3, 'Manish Kumar Dixit', 'EC-201'),
    ('Wednesday', 4, 'Agraj Tripathi',     'BS-203'),
    ('Wednesday', 5, 'Amir Khan',          'CS-251'),
    ('Wednesday', 6, 'Amir Khan',          'CS-251'),
    ('Wednesday', 7, 'Swati Gupta',        'CS-201'),
    ('Wednesday', 8, 'Swati Gupta',        'CS-201'),

    # THURSDAY
    ('Thursday', 1, 'Swati Gupta',        'CS-201'),
    ('Thursday', 2, 'Hemlata Pant',       'CS-202'),
    ('Thursday', 3, 'Manish Tiwari',      'BS-252'),
    ('Thursday', 4, 'Manish Tiwari',      'BS-252'),
    ('Thursday', 5, 'Manish Tiwari',      'BS-202'),
    ('Thursday', 6, 'Agraj Tripathi',     'BS-203'),
    ('Thursday', 7, 'Hemlata Pant',       'CS-202'),
    ('Thursday', 8, 'Hemlata Pant',       'CS-202'),

    # FRIDAY
    ('Friday', 1, 'Shubham Verma',      'EC-251'),
    ('Friday', 2, 'Shubham Verma',      'EC-251'),
    ('Friday', 3, 'Amit Sharma',        'TT-H-2'),
    ('Friday', 4, 'Agraj Tripathi',     'BS-203'),
    ('Friday', 5, 'Agraj Tripathi',     'BS-203'),
    ('Friday', 6, 'Manish Tiwari',      'BS-202'),
    ('Friday', 7, 'Manish Kumar Dixit', 'EC-201'),
    ('Friday', 8, 'Hemlata Pant',       'CS-202'),
]
for t in timetable:
    db.execute(
        """INSERT INTO timetable (day, lecture_no, teacher_name, subject)
           SELECT ?, ?, ?, ?
           WHERE NOT EXISTS (
               SELECT 1 FROM timetable
               WHERE day=? AND lecture_no=? AND teacher_name=? AND subject=?
           )""",
        (t[0], t[1], t[2], t[3], t[0], t[1], t[2], t[3])
    )

db.commit()
print("Database Ready!")
