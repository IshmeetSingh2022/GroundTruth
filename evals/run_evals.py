import json
import sys
import os
import time


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.graph import app

QUESTIONS_FILE = os.path.join(os.path.dirname(__file__), "questions.json")

def run_evals():
    with open(QUESTIONS_FILE) as f:
        questions = json.load(f)
    print(f"Questions loaded: {questions}")
    print(f"\n{'='*60}")
    print(f"Running eval harness — {len(questions)} questions")
    print(f"{'='*60}\n")

    results = []

    for i, question in enumerate(questions, 1):
        print(f"[{i}/{len(questions)}] {question}")
        print("-" * 50)

        initial = {
            "question": question,
            "notes": [],
            "log": [],
            "draft": "",
            "critique": "",
            "revision_count": 0,
            "targets": [],
        }

        config = {"configurable": {"thread_id": f"eval-{i}-{int(time.time())}"}}

        start = time.time()
        final_state = None

        seen_logs = 0
    for update in app.stream(initial, config, stream_mode="values"):
        logs = update.get("log", [])
        for line in logs[seen_logs:]:  
            print(f"  * {line}")
        seen_logs = len(logs)
        final_state = update

        duration = round(time.time() - start, 2)

        result = {
            "question": question,
            "confidence": final_state.get("confidence", 0.0),
            "confidence_reason": final_state.get("confidence_reason", ""),
            "notes_count": len(final_state.get("notes", [])),
            "revision_count": final_state.get("revision_count", 0),
            "duration_seconds": duration,
        }

        results.append(result)

        print(f"\n  ✅ Confidence: {result['confidence']:.0%}")
        print(f"  ⏱  Duration: {duration}s")
        print(f"  📝 Notes: {result['notes_count']}")
        print(f"  🔄 Revisions: {result['revision_count']}")
        print()

   
    print(f"\n{'='*60}")
    print("EVAL SUMMARY")
    print(f"{'='*60}")
    print(f"Questions run:     {len(results)}")
    print(f"Avg confidence:    {sum(r['confidence'] for r in results) / len(results):.0%}")
    print(f"Avg duration:      {sum(r['duration_seconds'] for r in results) / len(results):.1f}s")
    print(f"Avg notes:         {sum(r['notes_count'] for r in results) / len(results):.1f}")
    print(f"Avg revisions:     {sum(r['revision_count'] for r in results) / len(results):.1f}")
    print(f"{'='*60}\n")

    
    output_file = os.path.join(os.path.dirname(__file__), "results.json")
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {output_file}")

if __name__ == "__main__":
    run_evals()