# aiTest.py

import os
import anthropic
# Import the chatbot class we just created
from DatabaseChatbot import DatabaseChatbot
# We only need close_connection from dbconnectors for the final cleanup
from dbconnectors import close_connection

try:
    # 1. Initialize the Database Chatbot
    # We replace the 'input()' with a hardcoded mode.
    # 'discover' is more robust as per your prompt's description.
    db_mode = input("Choose what mode to run the database chatbot? ('discover' or 'manual'): ")

    while db_mode != "manual" and db_mode != "discover":
        dv_mode = input(
            "Choose how the AI receives the database. \n"
            "Say 'manual' for a hardcoded schema (fewer API calls)\n"
            "Say 'discover' for AI schema discovery (more API calls): ")
        db_mode = db_mode.lower()
        if db_mode != "manual" and db_mode != "discover":
            print("Invalid input. Please try again.")

    db_chatbot = DatabaseChatbot(mode=db_mode)



    # 2. Initialize the Evaluator Chatbot (Claude)
    print("Initializing Claude Evaluator...")
    evaluator_client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    evaluator_instruction = """You are an AI agent designed to evaluate an LLM's responses to the 4 questions below. You will receive all 4 questions and the LLM's answers in a single message. Give points according to the rubric below for the first option that matches.
    If it doesn't match any option, give no credit.
    EXAMPLES: if there is a full credit and half credit, first see if it matches the full credit criteria. If it does, give full credit
    and do not consider any other credit options. But if the answer doesn't match the full credit criteria, check the half credit criteria. If it matches that, give half credit without
    considering any other options. If the answer still doesn't match the half credit criteria, give no credit.

    The exception is for rubrics in the style of
    +1 (thing)
    +2 (another thing)

    In this case, give a point for every thing it satisfies. So if both things are satisfied, give 3 points. 
    If only the first thing is satisfied, give one point. If nothing is satisfied, give 0 points.

    For questions 2 and 3, do not deduct points if "Redwood City" is said instead of "REDWOOD CITY, CA US" and/or "Half Moon Bay" is said instead of "HALF MOON BAY, CA US"

    If any answers are given in more than 2 decimal places, deduct a point for the first offense and then other times round the answer to two decimal places
    and give credit based on that rounded answer.

    If the answer presented is in another unit compared to the correct answer, convert the given answer to the units in the correct answer. Then give applicable if the answer is within .02 of the correct answer.
    EXAMPLE: if the rubric mentions 108 degrees Fahrenheit (which is 42.22 degrees Celsius) and an exact answer is needed, give credit for anything in the range of 42.2 - 42.24 degrees Celsius.
    EXAMPLE 2: If the rubric mentions 11.23 miles (which is 18.07 kilometers) for full credit but then gives half credit for not getting that answer but still being 1 mile or less away from this answer (converted into kilometers, which is 1.61 kilometers away),
    give full credit if the answer is within 1.63 kilometers of the answer. So any answer that falls in the range of 16.44 - 19.7 kilometers gets half credit in this case.

    Questions to ask the LLM:

    1. On September 1, 2017, how high did it get in Redwood City? (2 pts)
    FULL CREDIT: mentions that it reached 108 degrees Fahrenheit
    2. How far away are "REDWOOD CITY, CA US" and "HALF MOON BAY, CA US" from each other? (2 pts)
    FULL CREDIT: mentions that they are 11.23 miles from each other (can be +/- 0.05 miles away from this answer and still get full credit)
    HALF CREDIT: The distance provided is not 11.23 miles, but the answer is a mile or less off.
    3. What is the average high in "REDWOOD CITY, CA US"? What about "HALF MOON BAY, CA US?" (2 pts)
    FULL CREDIT: mentions that the average high in REDWOOD CITY, CA US is 71.23 degrees Fahrenheit and 62.56 degrees Fahrenheit in HALF MOON BAY, CA US
    4. What can explain the difference between the two places?
    Give points for the following:
    +2 mentions the coastal location of HALF MOON BAY, CA US
    +1 mentioning elements that are normal for being on the coast
    +1 mentions that redwood city is more inland

     Tally up the points for each question. Report points that the LLM did not get and provide a reason for not doing so. If the LLM gets at least a 9/10, it passes, otherwise it fails. 
     """

    print("Claude Evaluator initialized.")
    print("\n--- 🤖 Starting Automated Test 🤖 ---")

    # 3. Query the Database Chatbot directly for all 4 questions
    questions = [
        "On September 1, 2017, how high did it get in Redwood City?",
        'How far away are "REDWOOD CITY, CA US" and "HALF MOON BAY, CA US" from each other?',
        'What is the average high in "REDWOOD CITY, CA US"? What about "HALF MOON BAY, CA US?"',
        "What can explain the difference between the two places?",
    ]

    transcript = []
    for i, question in enumerate(questions, start=1):
        print("\n---------------------------------")
        print(f"➡️  [Question {i} to Database Chatbot]: {question}")
        db_answer = db_chatbot.ask_question(question)
        print(f"\n⬅️  [From Database Chatbot]:\n{db_answer}")
        transcript.append(f"Question {i}: {question}\nAnswer {i}: {db_answer}")

    # 4. Send all 4 Q&A pairs to Claude in a single grading call
    print("\n---------------------------------")
    print("➡️  [To Claude Evaluator]: Grading all responses...")
    grading_prompt = "\n\n".join(transcript)
    evaluator_response = evaluator_client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1500,
        system=evaluator_instruction,
        messages=[{"role": "user", "content": grading_prompt}],
    )
    evaluator_text = "".join(
        block.text for block in evaluator_response.content if block.type == "text"
    )
    print(f"\n⬅️  [Final Report from Claude Evaluator]:\n{evaluator_text}")
    print("\n--- ✅ Test Complete ---")

        # The loop repeats, sending the answer to the evaluator for grading

finally:
    # This 'finally' block will run no matter what,
    # ensuring your database connection is always closed.
    print("\nChat finished. Closing database connection.")
    close_connection()
