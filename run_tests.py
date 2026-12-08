
import json
import time

from main import load_brand_brief, generate_posts, evaluate_posts
from pathlib import Path


BASE_DIR = Path(__file__).parent

test_ideas = [
    "Introduce our latest Pakistani traditional clothing collection.",
    "Highlight the beauty of embroidered three-piece suits.",
    "Showcase elegant dupattas and their detailed designs.",
    "Promote traditional outfits suitable for family gatherings.",
    "Introduce a collection inspired by timeless Eastern fashion.",
    "Highlight the refined embroidery and fabric details of our dresses.",
    "Showcase elegant outfits for festive occasions.",
    "Introduce beautiful traditional clothing for everyday elegance.",
    "Highlight the variety and sophistication of our clothing collection.",
    "Encourage customers to explore the latest collection at Khadejah Collection."
]


def main():

    brand = load_brand_brief()

    results = []

    passed_count = 0
    failed_count = 0

    print("\n10-IDEA CONTENT EVALUATION TEST")
    print("==============================")

    for index, idea in enumerate(test_ideas, start=1):

        print(f"\nTEST {index}/10")
        print("Idea:", idea)

        try:
            posts = generate_posts(idea, brand)

            evaluation = evaluate_posts(posts, brand)

            passed = evaluation["overall_passed"]

            if passed:
                passed_count += 1
                print("\nTEST RESULT: PASS")
            else:
                failed_count += 1
                print("\nTEST RESULT: NEEDS REVIEW")

            results.append({
                "test_number": index,
                "idea": idea,
                "status": "PASS" if passed else "NEEDS REVIEW",
                "evaluation": evaluation
            })

        except Exception as error:

            failed_count += 1

            print("\nTEST RESULT: ERROR")
            print("Reason:", error)

            results.append({
                "test_number": index,
                "idea": idea,
                "status": "ERROR",
                "error": str(error)
            })

        # Wait between requests to reduce the chance of rate limits.
        if index < len(test_ideas):
            print("\nWaiting 10 seconds before the next test...")
            time.sleep(10)

    total_tests = len(test_ideas)

    pass_rate = (passed_count / total_tests) * 100

    report = {
        "total_tests": total_tests,
        "passed": passed_count,
        "failed_or_errors": failed_count,
        "pass_rate": round(pass_rate, 2),
        "results": results
    }

    output_path = BASE_DIR / "test_results.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\nFINAL TEST SUMMARY")
    print("==================")
    print(f"Total ideas tested: {total_tests}")
    print(f"Passed: {passed_count}")
    print(f"Failed or errors: {failed_count}")
    print(f"Pass rate: {pass_rate:.2f}%")
    print(f"\nResults saved in: {output_path}")


if __name__ == "__main__":
    main()
