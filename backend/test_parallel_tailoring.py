"""
Test script for parallel tailoring system

Tests:
1. Analysis phase (job summary + score + proposed changes)
2. Parallel tailoring execution
3. Performance comparison
"""
import asyncio
import json
import time
from services.conversational_agent_service import ConversationalAgentService


# Sample job description
JOB_DESCRIPTION = """
Senior Software Engineer - Backend

We're seeking an experienced backend engineer to join our team.

Requirements:
- 5+ years Python development experience
- Strong FastAPI/Django expertise
- PostgreSQL and database optimization
- Docker, Kubernetes, AWS experience
- RESTful API design
- Microservices architecture
- CI/CD pipelines

Nice to have:
- Redis caching
- Message queues (RabbitMQ, Kafka)
- GraphQL
- Team leadership experience
"""

# Sample resume JSON
RESUME_JSON = {
    "personal_info": {
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "555-0123"
    },
    "professional_summary": "Software engineer with 4 years of experience in web development. Skilled in Python and JavaScript. Built several web applications using Django and React.",
    "experience": [
        {
            "company": "Tech Corp",
            "position": "Software Developer",
            "dates": "2020-Present",
            "location": "San Francisco, CA",
            "bullets": [
                "Developed web applications using Python and Django",
                "Worked with PostgreSQL databases",
                "Collaborated with team members on various projects"
            ]
        },
        {
            "company": "Startup Inc",
            "position": "Junior Developer",
            "dates": "2019-2020",
            "location": "Austin, TX",
            "bullets": [
                "Created REST APIs",
                "Fixed bugs and added features"
            ]
        }
    ],
    "projects": [
        {
            "name": "E-commerce Platform",
            "dates": "2021",
            "bullets": [
                "Built an online shopping website",
                "Used Django and PostgreSQL"
            ]
        },
        {
            "name": "Task Manager",
            "dates": "2020",
            "bullets": [
                "Created a todo app with React frontend",
                "Backend with Django REST framework"
            ]
        }
    ],
    "skills": {
        "Programming Languages": ["Python", "JavaScript", "Java"],
        "Frameworks": ["Django", "React"],
        "Databases": ["PostgreSQL", "MySQL"],
        "Tools": ["Git", "VS Code"]
    },
    "education": [
        {
            "degree": "Bachelor of Science in Computer Science",
            "school": "State University",
            "dates": "2015-2019",
            "location": "Austin, TX"
        }
    ]
}


async def test_analysis():
    """Test Step 1: Analysis"""
    print("=" * 60)
    print("TEST 1: JD & Resume Analysis")
    print("=" * 60)

    agent = ConversationalAgentService()

    start = time.time()
    analysis = await agent.analyze_jd_and_resume(JOB_DESCRIPTION, RESUME_JSON)
    duration = time.time() - start

    print(f"\n✅ Analysis completed in {duration:.2f}s\n")
    print(f"📊 Job Summary ({len(analysis['job_summary'].split())} words):")
    print(f"   {analysis['job_summary']}\n")
    print(f"🎯 Resume Score: {analysis['resume_score']}%\n")
    print(f"📝 Proposed Changes:")
    for section, change in analysis['proposed_changes'].items():
        print(f"   • {section}: {change}")

    return analysis


async def test_parallel_tailoring(analysis):
    """Test Step 2: Parallel Tailoring"""
    print("\n" + "=" * 60)
    print("TEST 2: Parallel Tailoring Execution")
    print("=" * 60)

    agent = ConversationalAgentService()

    print(f"\n🚀 Tailoring {len(analysis['proposed_changes'])} sections in parallel...\n")

    start = time.time()
    tailored_resume = await agent.execute_parallel_tailoring(analysis, RESUME_JSON)
    duration = time.time() - start

    print(f"✅ Tailoring completed in {duration:.2f}s\n")

    # Show what changed
    print("📋 Changes Summary:")
    for section in analysis['proposed_changes'].keys():
        original = RESUME_JSON.get(section)
        updated = tailored_resume.get(section)

        if isinstance(original, str) and isinstance(updated, str):
            print(f"\n   {section.upper()}:")
            print(f"   Before ({len(original)} chars): {original[:100]}...")
            print(f"   After ({len(updated)} chars): {updated[:100]}...")
        elif isinstance(original, list):
            print(f"\n   {section.upper()}: {len(original)} → {len(updated)} items")
        elif isinstance(original, dict):
            print(f"\n   {section.upper()}: {len(original)} → {len(updated)} categories")

    return tailored_resume, duration


async def test_individual_sections(analysis):
    """Test individual section tailoring (for comparison)"""
    print("\n" + "=" * 60)
    print("TEST 3: Sequential Tailoring (for comparison)")
    print("=" * 60)

    agent = ConversationalAgentService()
    job_summary = analysis['job_summary']
    proposed_changes = analysis['proposed_changes']

    section_times = {}

    # Test each section individually
    for section, change in proposed_changes.items():
        print(f"\n⏱️  Tailoring {section}...", end=" ")
        start = time.time()

        if section == "professional_summary":
            result = await agent.tailor_professional_summary(
                job_summary, change, RESUME_JSON.get(section, "")
            )
        elif section == "experience":
            result = await agent.tailor_experience(
                job_summary, change, RESUME_JSON.get(section, [])
            )
        elif section == "projects":
            result = await agent.tailor_projects(
                job_summary, change, RESUME_JSON.get(section, [])
            )
        elif section == "skills":
            result = await agent.tailor_skills(
                job_summary, change, RESUME_JSON.get(section, {})
            )
        else:
            result = await agent.tailor_generic_section(
                job_summary, change, section, RESUME_JSON.get(section)
            )

        duration = time.time() - start
        section_times[section] = duration
        print(f"✓ ({duration:.2f}s)")

    total_sequential = sum(section_times.values())

    print(f"\n📊 Sequential Total: {total_sequential:.2f}s")
    print(f"   Breakdown:")
    for section, duration in section_times.items():
        print(f"   • {section}: {duration:.2f}s")

    return total_sequential


async def main():
    """Run all tests"""
    print("\n🧪 PARALLEL TAILORING SYSTEM TEST")
    print("=" * 60)

    try:
        # Test 1: Analysis
        analysis = await test_analysis()

        if not analysis or not analysis.get('proposed_changes'):
            print("\n❌ Analysis failed or no changes proposed")
            return

        # Test 2: Parallel tailoring
        tailored_resume, parallel_time = await test_parallel_tailoring(analysis)

        # Test 3: Sequential tailoring (for comparison)
        sequential_time = await test_individual_sections(analysis)

        # Final comparison
        print("\n" + "=" * 60)
        print("PERFORMANCE COMPARISON")
        print("=" * 60)
        print(f"\n⏱️  Sequential: {sequential_time:.2f}s")
        print(f"⚡ Parallel:    {parallel_time:.2f}s")
        print(f"🚀 Speedup:     {(sequential_time / parallel_time):.2f}x faster")
        print(f"💾 Time saved:  {(sequential_time - parallel_time):.2f}s")

        # Calculate percentage improvement
        improvement = ((sequential_time - parallel_time) / sequential_time) * 100
        print(f"📈 Improvement: {improvement:.1f}%")

        print("\n✅ All tests passed!")

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
