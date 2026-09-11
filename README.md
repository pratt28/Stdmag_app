# 🎓 SMA — Student Management App

> A full-stack Django web application with **3 dedicated portals** (Admin, Teacher, Student) featuring QR-based attendance, auto-CGPA calculation, email alerts, and printable grade cards.

![Django](https://img.shields.io/badge/Django-4.x-green)
![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ✨ Features

### 🔐 Admin Portal

- 📊 **Analytics Dashboard** — Real-time stats, student growth charts, department strength (donut charts), year-wise summaries
- 👥 **CRUD Operations** — Add/Edit/Delete Students, Teachers, Departments, Subjects
- 📈 **Data Visualization** — Chart.js powered graphs and metrics
- 🏫 **Multi-department Support** — Manage multiple departments seamlessly

### 👨‍🏫 Teacher Portal

- 📅 **Attendance Sessions** — Create and manage class sessions
- 📲 **QR Code Check-in** — Students scan QR to mark attendance; verified by teacher with live countdown timer
- 📝 **Marks Upload** — Upload subject-wise marks for allotted subjects
- 🎓 **One-Click CGPA Calculation** — Auto-calculate SGPA/CGPA for all students
- ⚠️ **Low Attendance Alert** — Identify at-risk students & send warning emails instantly
- 📊 **Grade Card Generation** — View, access & print student grade cards on demand

### 🎒 Student Portal

- 📋 **Personal Attendance** — View attendance records & statistics
- 📊 **Marks & Grades** — Check subject-wise performance
- 🎓 **Grade Card Access** — Download/view personal grade card
- 👤 **Profile Management** — Update personal details

---

## 📸 Screenshots

| Admin Dashboard | Teacher Login | Teacher Dashboard |
| :---: | :---: | :---: |
| ![Admin Dashboard](screenshots/admin_dashboard.jpg) | ![Teacher Login](screenshots/teacher_login.jpg) | ![Teacher Dashboard](screenshots/teacher_dashboard.jpg) |

| Attendance Sessions | QR Check-in | Mark Attendance |
| :---: | :---: | :---: |
| ![Sessions](screenshots/sessions.jpg) | ![QR Code](screenshots/qr_checkin.jpg) | ![Mark Attendance](screenshots/mark_attendance.jpg) |

| Attendance Marked | Low Attendance Alert | Grade Card | Print Grade Card |
| :---: | :---: | :---: | :---: |
| ![Marked](screenshots/attendance_marked.jpg) | ![Low Attendance](screenshots/low_attendance.jpg) | ![Grade Card](screenshots/grade_card.jpg) | ![Print](screenshots/print_grade_card.jpg) |

---

## 🛠️ Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend** | Django 4.x, Python 3.10+ |
| **Frontend** | HTML5, CSS3, JavaScript |
| **Database** | SQLite (Dev)  |
| **Charts** | Chart.js |
| **QR Codes** | qrcode (Python library) |
| **Email** | Django SMTP I|
| **Styling** | Custom CSS with dark theme |
| **Print** | Print CSS for grade cards |

---

## 🚀 Live Demo

🔗 **[View Live Demo](YOUR_DEPLOYED_URL_HERE)**

**Demo Credentials:**

| Role | Username | Password |
| --- | --- | --- |
| Admin | `admin` | `admin123` |
| Teacher | `teacher1` | `teacher123` |
| Student | `student1` | `student123` |

---

## ⚡ Quick Start

### Prerequisites

- Python 3.10+
- pip
- Git



## 📁 Project Structure

```javascript
sma/
├── manage.py
├── requirements.txt
├── README.md
├── .gitignore
├── sma/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/          # User authentication & profiles
├── admin_portal/      # Admin dashboard & CRUD
├── teacher_portal/    # Teacher features
├── student_portal/    # Student features
├── attendance/        # QR attendance system
├── marks/             # Marks upload & CGPA
├── grades/            # Grade card generation
├── departments/       # Department management
├── subjects/          # Subject management
├── templates/         # HTML templates
├── static/            # CSS, JS, images
└── media/             # Uploaded files
```

---

## 🔧 Configuration

### Email Settings (for attendance alerts)

Add to your `settings.py` or `.env` file:

```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-email@gmail.com'
EMAIL_HOST_PASSWORD = 'your-app-password'
```

> 💡 For Gmail, use an [App Password](https://support.google.com/accounts/answer/185833) instead of your regular password.

### QR Code Settings

QR codes are generated dynamically for each attendance session and expire after **15 minutes** (configurable in `attendance/views.py`).

---

## 🎯 Key Features Explained

### QR-Based Attendance Flow

1. Teacher creates an attendance session
2. System generates a unique QR code + link
3. Students scan QR or visit the link
4. Students enter roll number & name → mark present
5. Teacher verifies attendance in real-time
6. QR expires after 15 minutes for security

### Auto CGPA Calculation

- Teacher uploads marks for each subject
- System calculates SGPA per semester
- CGPA is auto-computed across all semesters
- Grade cards are generated instantly

### Low Attendance Alert

- Set attendance threshold (e.g., 75%)
- System identifies students below threshold
- One-click email warning sent to students
- Track "At-Risk" students with visual indicators

---

## 🖨️ Print Grade Cards

Grade cards are optimized for printing with custom Print CSS:

- Clean, professional layout
- All subject details, credits, grades included
- Semester-wise performance history
- Works with browser print (Ctrl+P / Cmd+P)



## 🗺️ Roadmap

- [ ] Mobile-responsive student portal
- [ ] SMS notifications for attendance alerts
- [ ] Export data to Excel/PDF
- [ ] Parent portal access
- [ ] AI-powered attendance prediction
- [ ] Multi-language support

---



## 📝 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Built as a learning project to master Django and full-stack development
- Inspired by real academic management challenges
- Thanks to the Django community for amazing documentation

---

## 📬 Contact

**Your Name** — [@your_twitter](https://twitter.com/your_twitter) — your.email@example.com

Project Link: [https://github.com/YOUR_USERNAME/sma-student-management](https://github.com/YOUR_USERNAME/sma-student-management)

---

> ⭐ Star this repo if you found it helpful!