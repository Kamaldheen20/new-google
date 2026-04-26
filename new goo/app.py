"""
Google Workspace Dashboard
==========================
A web-based dashboard to control all Google Workspace features.

Run: streamlit run app.py
"""

import streamlit as st
import os
import re
from datetime import datetime

# Import Google Workspace functions
from google_workspace import (
    send_gmail,
    read_gmail,
    create_google_doc,
    create_google_sheet,
    append_google_sheet,
    create_calendar_event,
    list_calendar_events,
    upload_drive_file,
    get_credentials
)

# Page config
st.set_page_config(
    page_title="Google Workspace Dashboard",
    page_icon="📧",
    layout="wide"
)

# Simple AI Command Parser
def parse_command(command):
    """
    Parse natural language commands and extract intent and entities.
    """
    command = command.lower().strip()
    
    result = {
        'action': None,
        'recipient': None,
        'subject': None,
        'content_topic': None,
        'content': None,
        'title': None,
        'start_time': None,
        'end_time': None,
        'raw_command': command
    }
    
    # Email patterns
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, command)
    
    # Send email patterns
    if 'send' in command and ('mail' in command or 'email' in command):
        result['action'] = 'send_email'
        if emails:
            result['recipient'] = emails[0]
        
        # Extract topic/subject
        if 'about' in command:
            parts = command.split('about')
            if len(parts) > 1:
                topic_part = parts[1].strip()
                # Remove common prefixes
                topic_part = re.sub(r'^(the |a |an |to |for )', '', topic_part)
                # Clean up endings
                for ending in ['in the doc format', 'in doc format', 'in document format', 'document format', 'as doc', 'as document', 'in format']:
                    topic_part = topic_part.replace(ending, '').strip()
                result['subject'] = topic_part.title()
                result['content_topic'] = topic_part
    
    # Create document patterns
    elif 'create' in command and ('doc' in command or 'document' in command):
        result['action'] = 'create_doc'
        # Extract topic
        topic_part = command
        for prefix in ['create a doc about', 'create doc about', 'create a document about', 'create document about', 
                       'create a doc', 'create doc', 'create a document', 'create document']:
            topic_part = topic_part.replace(prefix, '').strip()
        # Clean up
        for ending in ['and send it', 'and send', 'and email', 'to ', 'for ']:
            topic_part = topic_part.split(ending)[0].strip()
        result['title'] = topic_part.title() if topic_part else "New Document"
    
    # Create calendar event patterns
    elif 'schedule' in command or 'meeting' in command or 'event' in command:
        result['action'] = 'create_event'
        # Try to extract event title
        for prefix in ['schedule a', 'schedule', 'create a event', 'create event', 'add a event', 'add event']:
            if prefix in command:
                parts = command.split(prefix)
                if len(parts) > 1:
                    result['title'] = parts[1].strip().title()
                break
    
    # Create sheet patterns  
    elif 'create' in command and 'sheet' in command:
        result['action'] = 'create_sheet'
        for prefix in ['create a sheet', 'create sheet', 'create a spreadsheet', 'create spreadsheet']:
            if prefix in command:
                parts = command.split(prefix)
                if len(parts) > 1:
                    result['title'] = parts[1].strip().title()
                break
    
    return result

# Generate content based on topic
def generate_simple_content(topic):
    """
    Generate simple plain text content for emails (without markdown formatting).
    """
    topic = topic.title()
    topic_lower = topic.lower()
    
    vowels = 'aeiouAEIOU'
    article = 'an' if topic[0] in vowels else 'a' if topic[0].isalpha() else ''
    
    return f"""{topic} - Overview

{article} {topic} is {article} significant subject that encompasses various aspects of knowledge and practice.

What is {topic}?
{topic} refers to a broad field that includes multiple dimensions and applications. It plays a crucial role in modern society and impacts various aspects of our daily lives.

Key Aspects:
- Fundamental concepts and core principles
- Historical development and evolution
- Current state and recent advancements
- Practical applications in various industries
- Real-world use cases and examples

Why is {topic} Important?
{topic} is essential because it provides valuable insights and solutions that address real-world challenges. Understanding {topic} can help individuals and organizations make informed decisions and stay competitive in today's rapidly evolving landscape.

Conclusion
{topic} continues to be a vital area of study and practice. Its relevance and impact will only grow as technology and society continue to evolve.

---
This email was sent from Google Workspace AI Assistant."""


def generate_content(topic):
    """
    Generate content about any topic using dynamic templates.
    In production, this would use an LLM API.
    """
    topic = topic.title()
    topic_lower = topic.lower()
    
    # Predefined content for common topics
    content_templates = {
        'ai': f"""Artificial Intelligence (AI) Overview
===================================

Date: {datetime.now().strftime('%Y-%m-%d')}

Introduction:
Artificial Intelligence refers to the simulation of human intelligence in machines programmed to think and learn like humans. It encompasses various subfields including machine learning, deep learning, and natural language processing.

Key Applications:
- Computer Vision
- Natural Language Processing
- Robotics
- Expert Systems
- Speech Recognition

Benefits of AI:
1. Automation of repetitive tasks
2. Improved decision-making
3. Enhanced accuracy
4. 24/7 availability
5. Personalization

Challenges:
- Ethical concerns
- Job displacement
- Privacy issues
- Bias in algorithms
- High implementation costs

Future Outlook:
AI continues to evolve rapidly, with advancements in generative AI, autonomous systems, and AI ethics becoming increasingly important.

---
Generated by Google Workspace AI Assistant""",
        
        'machine learning': f"""Machine Learning Overview
=========================

Date: {datetime.now().strftime('%Y-%m-%d')}

Introduction:
Machine Learning (ML) is a subset of AI that enables systems to learn and improve from experience without being explicitly programmed.

Types of Machine Learning:
1. Supervised Learning
2. Unsupervised Learning
3. Reinforcement Learning

Applications:
- Image Recognition
- Fraud Detection
- Recommendation Systems
- Medical Diagnosis
- Stock Market Prediction

---
Generated by Google Workspace AI Assistant""",
    }
    
    # Check for exact match or partial match
    for key, content in content_templates.items():
        if key in topic_lower:
            return content
    
    # Dynamic content generation for ANY topic
    return generate_dynamic_content(topic)


def generate_dynamic_content(topic):
    """
    Generate comprehensive content for ANY topic using dynamic templates.
    Creates a well-structured document for any subject.
    """
    topic = topic.title()
    
    # Determine article (a/an/the) based on topic
    vowels = 'aeiouAEIOU'
    article = 'an' if topic[0] in vowels else 'a' if topic[0].isalpha() else ''
    
    # Common topic categories and their specific points
    tech_topics = ['Python', 'Java', 'Javascript', 'Programming', 'Coding', 'Web Development', 
                   'Blockchain', 'Crypto', 'Cloud', 'Docker', 'Kubernetes', 'Devops', 'Cybersecurity']
    science_topics = ['Physics', 'Chemistry', 'Biology', 'Mathematics', 'Astronomy', 'Medicine']
    business_topics = ['Marketing', 'Finance', 'Investment', 'Startup', 'Entrepreneurship', 'Management']
    
    topic_is_tech = any(t.lower() in topic.lower() for t in tech_topics)
    topic_is_science = any(t.lower() in topic.lower() for t in science_topics)
    topic_is_business = any(t.lower() in topic.lower() for t in business_topics)
    
    if topic_is_tech:
        return generate_tech_content(topic, article)
    elif topic_is_science:
        return generate_science_content(topic, article)
    elif topic_is_business:
        return generate_business_content(topic, article)
    else:
        return generate_general_content(topic, article)


def generate_general_content(topic, article):
    """Generate content for general topics."""
    return f"""{topic} - Comprehensive Overview
=====================================

Date: {datetime.now().strftime('%Y-%m-%d')}

Introduction
------------
{article} {topic} is {article} significant subject that encompasses various aspects of knowledge and practice. This document provides a comprehensive overview of {topic}.

What is {topic}?
-----------------
{topic} refers to a broad field that includes multiple dimensions and applications. It plays a crucial role in modern society and impacts various aspects of our daily lives.

Key Aspects
-----------
1. **Fundamental Concepts**
   - Core principles and theories
   - Historical development
   - Current state of the field

2. **Practical Applications**
   - Industry applications
   - Real-world use cases
   - Everyday applications

3. **Importance and Impact**
   - Economic significance
   - Social implications
   - Future potential

Main Areas of Focus
-------------------
• Theoretical foundations
• Practical implementation
• Research and development
• Industry applications
• Career opportunities

Benefits
--------
1. Enhanced understanding of the subject
2. Practical skills development
3. Career advancement opportunities
4. Problem-solving capabilities
5. Innovation potential

Challenges and Considerations
-----------------------------
- Keeping up with developments
- Resource requirements
- Skill acquisition
- Practical implementation

Future Outlook
-------------
The future of {topic} looks promising with ongoing advancements and increasing importance in various sectors. Continued learning and adaptation will be key to success.

Conclusion
----------
{topic} represents {article} important area of study and practice. Understanding its fundamentals and applications can provide valuable insights and opportunities.

---
Generated by Google Workspace AI Assistant
Date: {datetime.now().strftime('%Y-%m-%d')}"""


def generate_tech_content(topic, article):
    """Generate content for technology topics."""
    return f"""{topic} - Complete Technical Guide
==================================

Date: {datetime.now().strftime('%Y-%m-%d')}

Table of Contents
------------------
1. Introduction
2. What is {topic}?
3. Key Features
4. Getting Started
5. Practical Applications
6. Best Practices
7. Common Use Cases
8. Tools and Resources
9. Career Opportunities
10. Conclusion

Introduction
------------
This comprehensive guide covers {topic}, {article} essential technology in today's digital landscape. Whether you're a beginner or experienced professional, this document will help you understand and apply {topic}.

What is {topic}?
-----------------
{topic} is {article} powerful technology that enables developers and organizations to build robust solutions. It provides a foundation for creating efficient, scalable, and maintainable applications.

Key Features
------------
• High performance and efficiency
• Extensive ecosystem and libraries
• Strong community support
• Cross-platform compatibility
• Robust security features
• Scalability options

Getting Started
---------------
1. Installation and Setup
2. Basic syntax and structure
3. Your first project
4. Understanding core concepts
5. Working with dependencies

Practical Applications
---------------------
- Web application development
- API development and integration
- Data processing and analysis
- Automation and scripting
- Machine learning and AI
- Cloud services integration

Best Practices
--------------
1. Follow coding standards and conventions
2. Write clean, readable code
3. Implement proper error handling
4. Use version control
5. Write documentation
6. Test thoroughly
7. Optimize performance

Common Use Cases
---------------
- Building RESTful APIs
- Creating web applications
- Developing microservices
- Data processing pipelines
- Automation scripts
- Enterprise solutions

Tools and Resources
-------------------
Official Documentation: docs.{topic.lower()}.com
Community Forums: community.{topic.lower()}.com
Learning Resources: tutorials and courses
IDE Support: Multiple editors available

Career Opportunities
--------------------
{topic} skills are in high demand. Career paths include:
- Software Developer
- Backend Engineer
- Full Stack Developer
- DevOps Engineer
- Cloud Architect
- Technical Lead

Future Trends
------------
The demand for {topic} continues to grow with:
- Increased cloud adoption
- Microservices architecture
- AI/ML integration
- Edge computing
- Serverless computing

Conclusion
----------
{topic} is {article} valuable technology with vast potential. Learning {topic} can significantly boost your career and enable you to build powerful applications.

---
Generated by Google Workspace AI Assistant
Date: {datetime.now().strftime('%Y-%m-%d')}"""


def generate_science_content(topic, article):
    """Generate content for science topics."""
    return f"""{topic} - Scientific Overview
================================

Date: {datetime.now().strftime('%Y-%m-%d')}

Introduction
------------
{topic} is {article} fundamental field of science that contributes to our understanding of the natural world. This document provides an in-depth exploration of {topic}.

What is {topic}?
-----------------
{topic} is the scientific study of {topic.lower()}, encompassing theoretical foundations, experimental methods, and practical applications.

Key Concepts
------------
1. Fundamental Principles
   - Core theories and laws
   - Basic definitions
   - Foundational concepts

2. Main Branches
   - Theoretical research
   - Applied research
   - Experimental methods

3. Important Discoveries
   - Historical milestones
   - Recent breakthroughs
   - Future directions

Applications
------------
- Research and development
- Industry applications
- Medical advances
- Technology development
- Environmental studies

Methodology
-----------
1. Observation and hypothesis
2. Experimental design
3. Data collection
4. Analysis and interpretation
5. Conclusion and publication

Significance
------------
{topic} plays a crucial role in:
- Advancing human knowledge
- Solving real-world problems
- Improving quality of life
- Driving technological innovation

Career Paths
------------
- Research Scientist
- Lab Technician
- Professor/Educator
- Industry Researcher
- Technical Consultant

Future Research
---------------
Ongoing research in {topic} continues to uncover new possibilities and applications.

Conclusion
----------
{topic} remains {article} vital scientific discipline with endless opportunities for discovery and innovation.

---
Generated by Google Workspace AI Assistant
Date: {datetime.now().strftime('%Y-%m-%d')}"""


def generate_business_content(topic, article):
    """Generate content for business topics."""
    return f"""{topic} - Business Guide
============================

Date: {datetime.now().strftime('%Y-%m-%d')}

Executive Summary
-----------------
This document provides a comprehensive overview of {topic} and its applications in the business world.

What is {topic}?
-----------------
{topic} refers to {article} business practice that involves strategic planning, implementation, and management of various business activities.

Key Components
--------------
1. **Strategic Planning**
   - Setting objectives
   - Market analysis
   - Competitive positioning

2. **Implementation**
   - Resource allocation
   - Team coordination
   - Process optimization

3. **Performance Management**
   - KPIs and metrics
   - Monitoring and evaluation
   - Continuous improvement

Benefits for Organizations
--------------------------
1. Improved efficiency
2. Better decision-making
3. Increased profitability
4. Competitive advantage
5. Sustainable growth

Implementation Steps
--------------------
1. Assessment and planning
2. Strategy development
3. Resource mobilization
4. Execution and monitoring
5. Evaluation and optimization

Best Practices
--------------
- Data-driven decision making
- Customer focus
- Agile methodology
- Risk management
- Regular assessment

Common Challenges
------------------
- Resource constraints
- Change management
- Market competition
- Technology adoption
- Talent acquisition

Industry Applications
--------------------
- Startup ecosystem
- Corporate enterprises
- Non-profit organizations
- Government sectors
- International business

Future Trends
-------------
The landscape of {topic} is evolving with:
- Digital transformation
- AI integration
- Sustainable practices
- Remote work models
- Global expansion

Conclusion
----------
{topic} is essential for business success in today's competitive environment.

---
Generated by Google Workspace AI Assistant
Date: {datetime.now().strftime('%Y-%m-%d')}"""

# Sidebar navigation
st.sidebar.title("🚀 Google Workspace")
page = st.sidebar.radio("Select Action:", [
    "🤖 AI Command",
    "📅 Calendar",
    "📧 Gmail",
    "📄 Google Docs",
    "📊 Google Sheets",
    "☁️ Drive Upload"
])

# AI Command Page
if page == "🤖 AI Command":
    st.title("🤖 AI Command Center")
    st.markdown("### Give commands in plain English!")
    
    st.info("💡 Example commands:")
    st.code("• send a mail to john@gmail.com about ai")
    st.code("• create a doc about machine learning and send to john@gmail.com")
    st.code("• create a document about Python programming")
    st.code("• schedule a meeting tomorrow at 3pm")
    st.code("• create a sheet for budget tracking")
    
    st.markdown("---")
    
    # Command input
    command = st.text_area("Enter your command:", 
                          placeholder="e.g., send a mail to dheenkamal681@gmail.com about AI in doc format",
                          height=80)
    
    if st.button("🚀 Execute Command", type="primary"):
        if command:
            with st.spinner("Processing your command..."):
                # Parse the command
                parsed = parse_command(command)
                
                st.subheader("📋 Parsed Command:")
                st.json(parsed)
                
                # Execute based on parsed intent
                result_container = st.container()
                
                with result_container:
                    if parsed['action'] == 'send_email':
                        st.markdown("### ✉️ Sending Email...")
                        
                        # Determine content - use simple plain text for emails
                        if parsed['content_topic']:
                            content = generate_simple_content(parsed['content_topic'])
                            subject = parsed['subject'] or parsed['content_topic'].title()
                        else:
                            content = parsed['content'] or "No content provided"
                            subject = parsed['subject'] or "No subject"
                        
                        st.write(f"**To:** {parsed['recipient']}")
                        st.write(f"**Subject:** {subject}")
                        with st.expander("View Email Content"):
                            st.write(content)
                        
                        # Send the email
                        email_result = send_gmail(parsed['recipient'], subject, content)
                        if email_result.get('status') == 'success':
                            st.success(f"✅ Email sent successfully to {parsed['recipient']}!")
                        else:
                            st.error(f"❌ Failed to send email: {email_result.get('message')}")
                    
                    elif parsed['action'] == 'create_doc':
                        st.markdown("### 📄 Creating Document...")
                        
                        title = parsed['title'] or parsed['content_topic'] or "New Document"
                        content = generate_content(parsed['content_topic'] or title)
                        
                        doc_result = create_google_doc(title, content)
                        if doc_result.get('status') == 'success':
                            st.success(f"✅ Document created!")
                            st.markdown(f"[Open Document]({doc_result.get('web_link')})")
                        else:
                            st.error(f"❌ Failed: {doc_result.get('message')}")
                    
                    elif parsed['action'] == 'create_event':
                        st.markdown("### 📅 Creating Event...")
                        
                        title = parsed['title'] or "New Event"
                        now = datetime.now()
                        
                        # Try to parse time from command
                        start_time = f"{now.strftime('%Y-%m-%d')}T15:00:00"
                        end_time = f"{now.strftime('%Y-%m-%d')}T16:00:00"
                        
                        event_result = create_calendar_event(title, start_time, end_time)
                        if event_result.get('status') == 'success':
                            st.success(f"✅ Event created!")
                            st.markdown(f"[View Event]({event_result.get('html_link')})")
                        else:
                            st.error(f"❌ Failed: {event_result.get('message')}")
                    
                    elif parsed['action'] == 'create_sheet':
                        st.markdown("### 📊 Creating Spreadsheet...")
                        
                        title = parsed['title'] or "New Spreadsheet"
                        
                        sheet_result = create_google_sheet(title)
                        if sheet_result.get('status') == 'success':
                            st.success(f"✅ Spreadsheet created!")
                            st.markdown(f"[Open Sheet]({sheet_result.get('web_link')})")
                        else:
                            st.error(f"❌ Failed: {sheet_result.get('message')}")
                    
                    else:
                        st.warning("⚠️ Could not understand the command. Try one of the example commands above.")
        else:
            st.warning("Please enter a command!")

# Calendar Page
elif page == "📅 Calendar":
    st.title("📅 Calendar Dashboard")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Upcoming Events")
        if st.button("🔄 Refresh Events"):
            st.rerun()
        
        events = list_calendar_events(max_results=10)
        if events:
            for event in events:
                with st.expander(f"📅 {event.get('summary', 'No title')}"):
                    st.write(f"**Start:** {event.get('start', 'N/A')}")
                    st.write(f"**End:** {event.get('end', 'N/A')}")
                    if event.get('html_link'):
                        st.markdown(f"[Open in Calendar]({event['html_link']})")
        else:
            st.info("No upcoming events found.")
    
    with col2:
        st.subheader("➕ Create Event")
        with st.form("create_event"):
            title = st.text_input("Event Title", placeholder="Meeting with team")
            start_time = st.text_input("Start Time (ISO format)", placeholder="2026-03-01T10:00:00", help="Format: YYYY-MM-DDTHH:MM:SS")
            end_time = st.text_input("End Time (ISO format)", placeholder="2026-03-01T11:00:00", help="Format: YYYY-MM-DDTHH:MM:SS")
            location = st.text_input("Location", placeholder="Google Meet or office")
            description = st.text_area("Description")
            submit = st.form_submit_button("Create Event")
            
            if submit and title and start_time and end_time:
                result = create_calendar_event(title, start_time, end_time, description, location)
                if result.get('status') == 'success':
                    st.success(f"✅ Event created!")
                    st.markdown(f"[View Event]({result.get('html_link')})")
                else:
                    st.error(f"❌ Error: {result.get('message')}")

# Gmail Page
elif page == "📧 Gmail":
    st.title("📧 Gmail Dashboard")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("✉️ Send Email")
        with st.form("send_email"):
            to = st.text_input("To (email)", placeholder="recipient@gmail.com")
            subject = st.text_input("Subject", placeholder="Hello!")
            body = st.text_area("Message", placeholder="Write your message here...")
            submit = st.form_submit_button("Send Email")
            
            if submit and to and subject and body:
                result = send_gmail(to, subject, body)
                if result.get('status') == 'success':
                    st.success(f"✅ Email sent to {to}!")
                else:
                    st.error(f"❌ Error: {result.get('message')}")
    
    with col2:
        st.subheader("📥 Read Emails")
        query = st.text_input("Search Query", placeholder="from:someone@gmail.com")
        if st.button("🔍 Search Emails"):
            emails = read_gmail(query, max_results=5)
            if emails and emails[0].get('status') != 'error':
                for email in emails:
                    with st.expander(f"📧 {email.get('snippet', 'No subject')[:50]}..."):
                        st.write(email.get('snippet', ''))
            else:
                st.info("No emails found.")

# Google Docs Page
elif page == "📄 Google Docs":
    st.title("📄 Google Docs Dashboard")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📝 Create Document")
        with st.form("create_doc"):
            title = st.text_input("Document Title", placeholder="My New Document")
            content = st.text_area("Initial Content", placeholder="Start writing...")
            submit = st.form_submit_button("Create Document")
            
            if submit and title:
                result = create_google_doc(title, content)
                if result.get('status') == 'success':
                    st.success(f"✅ Document created!")
                    st.markdown(f"[Open Document]({result.get('web_link')})")
                else:
                    st.error(f"❌ Error: {result.get('message')}")
    
    with col2:
        st.subheader("📚 Recent Documents")
        st.info("Your Google Docs will appear here after you create them using this dashboard.")

# Google Sheets Page
elif page == "📊 Google Sheets":
    st.title("📊 Google Sheets Dashboard")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Create Spreadsheet")
        with st.form("create_sheet"):
            title = st.text_input("Sheet Title", placeholder="My New Sheet")
            submit = st.form_submit_button("Create Sheet")
            
            if submit and title:
                result = create_google_sheet(title)
                if result.get('status') == 'success':
                    st.success(f"✅ Spreadsheet created!")
                    st.markdown(f"[Open Sheet]({result.get('web_link')})")
                else:
                    st.error(f"❌ Error: {result.get('message')}")
    
    with col2:
        st.subheader("➕ Add Data to Sheet")
        with st.form("add_data"):
            sheet_id = st.text_input("Spreadsheet ID", placeholder="Enter spreadsheet ID")
            data_input = st.text_area("Data (comma-separated rows)", placeholder="Name, Age, City\nJohn, 25, NYC\nJane, 30, LA")
            submit = st.form_submit_button("Add Data")
            
            if submit and sheet_id and data_input:
                # Parse the data
                rows = []
                for line in data_input.strip().split('\n'):
                    rows.append([cell.strip() for cell in line.split(',')])
                
                result = append_google_sheet(sheet_id, rows)
                if result.get('status') == 'success':
                    st.success(f"✅ Added {result.get('updated_cells')} cells!")
                else:
                    st.error(f"❌ Error: {result.get('message')}")

# Drive Upload Page
elif page == "☁️ Drive Upload":
    st.title("☁️ Google Drive Dashboard")
    
    st.subheader("📤 Upload File to Drive")
    with st.form("upload_drive"):
        file_name = st.text_input("File Name", placeholder="my_document.txt")
        file_path = st.text_input("File Path", placeholder="C:/path/to/file.txt")
        submit = st.form_submit_button("Upload")
        
        if submit and file_name and file_path:
            result = upload_drive_file(file_name, file_path)
            if result.get('status') == 'success':
                st.success(f"✅ File uploaded!")
                st.markdown(f"[Open in Drive]({result.get('web_link')})")
            else:
                st.error(f"❌ Error: {result.get('message')}")

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("**Google Workspace Dashboard**")
st.sidebar.markdown("Built with Streamlit + Google APIs")
