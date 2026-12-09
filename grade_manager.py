"""Student grade management CLI in a single module."""

import difflib
from typing import Dict, List, Optional, Tuple


def compute_grade(mark: float) -> str:
    """Return letter grade for a numeric mark from 0 to 100."""
    grade = "E"
    try:
        numeric_mark = float(mark)
        if numeric_mark < 0 or numeric_mark > 100:
            raise ValueError("Mark must be between 0 and 100.")
        if numeric_mark >= 90:
            grade = "A"
        elif numeric_mark >= 80:
            grade = "B"
        elif numeric_mark >= 70:
            grade = "C"
        elif numeric_mark >= 60:
            grade = "D"
        else:
            grade = "E"
    except (TypeError, ValueError) as exc:
        print(f"[Error] Invalid mark '{mark}': {exc}")
        grade = "N/A"
    finally:
        pass
    return grade


def prompt_student_count() -> int:
    """Prompt user for how many student records to enter."""
    count = 0
    while True:
        try:
            raw_count = input("How many student details will be entered? ").strip()
            parsed = int(raw_count)
            if parsed < 0:
                print("[Input Error] Please enter zero or a positive whole number.")
                continue
            count = parsed
            break
        except ValueError:
            print("[Input Error] Invalid number. Please enter a whole number (e.g., 5).")
        except (EOFError, KeyboardInterrupt):
            print("\n[Info] Input interrupted. Entering 0 students.")
            count = 0
            break
        finally:
            pass
    return count


def parse_student_kv_line(raw_line: str) -> Optional[Dict[str, object]]:
    """Parse a key=value line containing Student Id, Student Name, and Student Marks."""
    student_record: Optional[Dict[str, object]] = None
    try:
        if not raw_line or not raw_line.strip():
            raise ValueError("Empty input received.")

        pairs: Dict[str, str] = {}
        parts = [part.strip() for part in raw_line.split(",")]
        for part in parts:
            if "=" not in part:
                raise ValueError(f"Expected key=value format, got '{part}'.")
            key, val = part.split("=", 1)
            norm_key = key.strip().lower().replace("_", " ").replace("-", " ")
            clean_val = val.strip().strip('"').strip("'")
            pairs[norm_key] = clean_val

        student_id = pairs.get("student id") or pairs.get("id")
        student_name = pairs.get("student name") or pairs.get("name")
        raw_marks = (
            pairs.get("student marks")
            or pairs.get("student mark")
            or pairs.get("marks")
            or pairs.get("mark")
        )

        if not student_id:
            raise ValueError("Missing 'Student Id'.")
        if not student_name:
            raise ValueError("Missing 'Student Name'.")
        if raw_marks is None or raw_marks == "":
            raise ValueError("Missing 'Student Marks'.")

        mark_val = float(raw_marks)
        if mark_val < 0 or mark_val > 100:
            raise ValueError("Mark must be in the range 0 to 100.")

        grade = compute_grade(mark_val)
        if grade == "N/A":
            raise ValueError("Could not compute a valid grade.")

        student_record = {
            "id": student_id,
            "name": student_name,
            "mark": mark_val,
            "grade": grade,
        }
    except ValueError as exc:
        print(f"[Format Error] {exc}")
        print(
            "Example format: Student Id=101, Student Name=Rohan Kumar, Student Marks=84"
        )
        student_record = None
    except Exception as exc:
        print(f"[Unexpected Error] Failed to parse student entry: {exc}")
        student_record = None
    finally:
        pass
    return student_record


def add_students(records: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect a requested count of student key-value entries and append valid ones."""
    updated_records = list(records)
    try:
        total = prompt_student_count()
        entered = 0
        while entered < total:
            try:
                line = input(
                    f"Student {entered + 1} of {total} "
                    "(Student Id=..., Student Name=..., Student Marks=...): "
                )
                record = parse_student_kv_line(line)
                if record is not None:
                    updated_records.append(record)
                    entered += 1
                    print(
                        f"[Saved] {record['id']} | {record['name']} | "
                        f"{record['mark']} | Grade: {record['grade']}"
                    )
                else:
                    print("[Retry] Please re-enter this student's details.")
            except (EOFError, KeyboardInterrupt):
                print("\n[Info] Stopped early during student entry.")
                break
    except Exception as exc:
        print(f"[Error] Problem while adding students: {exc}")
    finally:
        pass
    return updated_records


def find_close_matches(
    query: str, records: List[Dict[str, object]], max_matches: int = 3
) -> List[Dict[str, object]]:
    """Return student records whose ID or Name closely matches the search query."""
    matches: List[Dict[str, object]] = []
    try:
        cleaned_query = query.strip().lower()
        if not cleaned_query or not records:
            return []

        scored_records: List[Tuple[float, Dict[str, object]]] = []
        for rec in records:
            rec_id = str(rec.get("id", "")).strip()
            rec_name = str(rec.get("name", "")).strip()

            id_ratio = difflib.SequenceMatcher(
                None, cleaned_query, rec_id.lower()
            ).ratio()
            name_ratio = difflib.SequenceMatcher(
                None, cleaned_query, rec_name.lower()
            ).ratio()

            # Also check token/substring similarity for partial name matches
            token_boost = 0.0
            if cleaned_query in rec_name.lower() or cleaned_query in rec_id.lower():
                token_boost = 0.25
            else:
                query_words = cleaned_query.split()
                name_words = rec_name.lower().split()
                if query_words and name_words:
                    word_scores = [
                        max(
                            (
                                difflib.SequenceMatcher(None, qw, nw).ratio()
                                for nw in name_words
                            ),
                            default=0.0,
                        )
                        for qw in query_words
                    ]
                    token_boost = (sum(word_scores) / len(word_scores)) * 0.2

            best_score = min(1.0, max(id_ratio, name_ratio) + token_boost)
            if best_score >= 0.45:
                scored_records.append((best_score, rec))

        scored_records.sort(key=lambda item: item[0], reverse=True)
        matches = [rec for _, rec in scored_records[:max_matches]]
    except Exception as exc:
        print(f"[Search Error] Could not compute close matches: {exc}")
        matches = []
    finally:
        pass
    return matches


def delete_student(records: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Delete a student by Student ID or Student Name, suggesting close matches if not found."""
    updated_records = list(records)
    try:
        if not updated_records:
            print("\nNo student records available to delete.\n")
            return updated_records

        search_key = input(
            "Enter Student ID or Student Name to delete (or press Enter to cancel): "
        ).strip()
        if not search_key:
            print("[Cancelled] Delete operation cancelled.")
            return updated_records

        normalized_key = search_key.lower()
        exact_matches = [
            rec
            for rec in updated_records
            if str(rec.get("id", "")).strip().lower() == normalized_key
            or str(rec.get("name", "")).strip().lower() == normalized_key
        ]

        if len(exact_matches) == 1:
            target = exact_matches[0]
            updated_records.remove(target)
            print(
                f"[Deleted] Removed student '{target['name']}' (ID: {target['id']})."
            )
            return updated_records

        if len(exact_matches) > 1:
            print(f"[Multiple Matches] Found {len(exact_matches)} records for '{search_key}':")
            for idx, rec in enumerate(exact_matches, start=1):
                print(
                    f"  {idx}. ID: {rec['id']} | Name: {rec['name']} | "
                    f"Mark: {float(rec['mark']):.2f} | Grade: {rec['grade']}"
                )
            selected_id = input(
                "Enter the exact Student ID to confirm deletion (or press Enter to cancel): "
            ).strip().lower()
            removed = False
            for rec in list(updated_records):
                if str(rec.get("id", "")).strip().lower() == selected_id:
                    updated_records.remove(rec)
                    print(
                        f"[Deleted] Removed student '{rec['name']}' (ID: {rec['id']})."
                    )
                    removed = True
                    break
            if not removed:
                print("[Cancelled] No matching Student ID selected; nothing deleted.")
            return updated_records

        # Not found: suggest close matches
        print(f"[Not Found] No student matching '{search_key}' was found.")
        suggestions = find_close_matches(search_key, updated_records)
        if suggestions:
            print("Did you mean one of these students?")
            for idx, rec in enumerate(suggestions, start=1):
                print(
                    f"  {idx}. ID: {rec['id']} | Name: {rec['name']} | "
                    f"Mark: {float(rec['mark']):.2f} | Grade: {rec['grade']}"
                )
            pick = input(
                "Enter the number to delete a suggested match, or press Enter to skip: "
            ).strip()
            if pick.isdigit():
                pick_idx = int(pick) - 1
                if 0 <= pick_idx < len(suggestions):
                    chosen = suggestions[pick_idx]
                    updated_records.remove(chosen)
                    print(
                        f"[Deleted] Removed student '{chosen['name']}' (ID: {chosen['id']})."
                    )
                else:
                    print("[Info] Selection out of range; no student deleted.")
            else:
                print("[Info] No student deleted.")
        else:
            print("No similar student IDs or names found.")
    except (EOFError, KeyboardInterrupt):
        print("\n[Info] Delete interrupted; no student deleted.")
    except Exception as exc:
        print(f"[Error] Could not delete student: {exc}")
    finally:
        pass
    return updated_records


def compute_statistics(
    records: List[Dict[str, object]],
) -> Optional[Tuple[float, float, str, float, str]]:
    """Calculate class average, highest mark with student name(s), and lowest mark with student name(s)."""
    stats: Optional[Tuple[float, float, str, float, str]] = None
    try:
        if not records:
            return None

        marks = [float(item["mark"]) for item in records]
        avg_mark = sum(marks) / len(marks)
        high_mark = max(marks)
        low_mark = min(marks)

        high_names = ", ".join(
            str(item["name"]) for item in records if float(item["mark"]) == high_mark
        )
        low_names = ", ".join(
            str(item["name"]) for item in records if float(item["mark"]) == low_mark
        )

        stats = (avg_mark, high_mark, high_names, low_mark, low_names)
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        print(f"[Stats Error] Unable to compute statistics: {exc}")
        stats = None
    finally:
        pass
    return stats


def display_results(records: List[Dict[str, object]]) -> None:
    """Print an aligned table of students along with average, highest, and lowest marks."""
    try:
        if not records:
            print("\nNo student records stored yet. Choose 'add' first.\n")
            return

        id_width = max(len("ID"), *(len(str(r["id"])) for r in records))
        name_width = max(len("Name"), *(len(str(r["name"])) for r in records))
        mark_width = max(len("Mark"), *(len(f"{float(r['mark']):.2f}") for r in records))
        grade_width = max(len("Grade"), *(len(str(r["grade"])) for r in records))

        header = (
            f"{'ID':<{id_width}} | "
            f"{'Name':<{name_width}} | "
            f"{'Mark':>{mark_width}} | "
            f"{'Grade':^{grade_width}}"
        )
        separator = "-" * len(header)

        print("\n" + separator)
        print(header)
        print(separator)
        for rec in records:
            mark_str = f"{float(rec['mark']):.2f}"
            print(
                f"{str(rec['id']):<{id_width}} | "
                f"{str(rec['name']):<{name_width}} | "
                f"{mark_str:>{mark_width}} | "
                f"{str(rec['grade']):^{grade_width}}"
            )
        print(separator)

        stats = compute_statistics(records)
        if stats is not None:
            avg_mark, high_mark, high_names, low_mark, low_names = stats
            print(f"Class Average : {avg_mark:.2f}")
            print(f"Highest Mark  : {high_mark:.2f}({high_names})")
            print(f"Lowest Mark   : {low_mark:.2f}({low_names})")
        print()
    except Exception as exc:
        print(f"[Display Error] Could not display results: {exc}")
    finally:
        pass


def menu_loop() -> None:
    """Run the interactive add / show / delete / quit menu loop."""
    students: List[Dict[str, object]] = []
    try:
        print("Hello, Welcome to the Student Grade Manager Application !!!")
        while True:
            try:
                print("--- Student Grade Manager ---")
                print("  add    - Add student records")
                print("  show   - Show table and statistics")
                print("  delete - Delete a student by ID or Name")
                print("  quit   - Exit program")
                choice = input("Enter command (add/show/delete/quit): ").strip().lower()

                if choice == "add":
                    students = add_students(students)
                elif choice == "show":
                    display_results(students)
                elif choice == "delete":
                    students = delete_student(students)
                elif choice == "quit":
                    print("Exiting Student Grade Manager. Goodbye!")
                    break
                else:
                    print(
                        f"[Invalid Choice] '{choice}' is not recognized. "
                        "Use 'add', 'show', 'delete', or 'quit'."
                    )
            except (EOFError, KeyboardInterrupt):
                print("\n[Info] Interrupt received. Exiting cleanly.")
                break
    except Exception as exc:
        print(f"[Fatal Error] Unexpected loop error: {exc}")
    finally:
        print("Session ended.")


if __name__ == "__main__":
    menu_loop()