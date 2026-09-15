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
| Admin Dashboard |

<img width="400" height="400" alt="image" src="https://github.com/user-attachments/assets/d7b44d4d-d37b-4a2a-9ec6-7b11dda348be" />

| Teacher Dashboard |

<img width="600" height="400" alt="image" src="https://github.com/user-attachments/assets/085eb978-088b-4079-9a8c-3d9cb2e10c21" />

| Attendance Sessions |

<img width="600" height="400" alt="image" src="https://github.com/user-attachments/assets/45f6bcba-6b2c-4549-860f-4a7bb8745335" />


|QR Check-in | 

<img width="600" height="400" alt="image" src="https://github.com/user-attachments/assets/6cb558b5-258a-4460-8df1-80d856d05ae0" />

| Mark Attendance |

<img width="600" height="400" alt="image" src="https://github.com/user-attachments/assets/aab1bed3-a1f8-4c76-8853-03916ed718fe" />


| Low Attendance Alert |

<img width="600" height="400" alt="image" src="https://github.com/user-attachments/assets/6a68adb5-1af1-45b8-8357-d20a3b5acaa3" />

| Grade Card |

<img width="600" height="400" alt="image" src="https://github.com/user-attachments/assets/58dad6ea-2da3-4d12-b6d7-630e9ffe4886" />

| Print Grade Card |

<img width="800" height="600" alt="image" src="https://github.com/user-attachments/assets/a427ccf4-a5a7-4117-bc60-f9ecd18a74a6" />

---

## 🛠️ Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend** | Django 6.0.6, Python 3.14.0 |
| **Frontend** | HTML5, CSS3, JavaScript |
| **Database** | SQLite (Dev)  |
| **Charts** | Chart.js |
| **QR Codes** | qrcode (Python library) |
| **Email** | Django SMTP |
| **Styling** | Custom CSS with dark theme |
| **Print** | Print CSS for grade cards |

---

## 🚀 Live Demo

🔗 **will provide shortly**

## ⚡ Quick Start

### Prerequisites

- Python 3.14.0
- Django 6.0.6
- pip
- Git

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

QR codes are generated dynamically for each attendance session and expire after **15 minutes** 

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
- [ ] SMS notifications for attendance alerts and email through sendgrid
- [ ] Export data to Excel/PDF
- [ ] Parent portal access
- [ ] AI-powered attendance prediction
- [ ] Multi-language support

---

## 🙏 Acknowledgments

- Built as a learning project to master Django and full-stack development
- Inspired by real academic management challenges
- Thanks to the Django community for amazing documentation

---

## 📬 Contact

**Bhabika Bhadra** — bbhabika111@gmail.com
**Pratyush Prakash Sahoo -pratyushprakashsahoo28@gmail.com

Project Link: [https://github.com/YOUR_USERNAME/sma-student-management](https://github.com/YOUR_USERNAME/sma-student-management)

---

> ⭐ Star this repo if you found it helpful!
