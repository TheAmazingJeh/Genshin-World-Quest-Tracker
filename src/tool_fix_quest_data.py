"""

This is a tool to flatten the nested quest data structure in completedQuestData.json and
translate quest identifiers using the provided mapping. It supports both ID-based and
actual quest-name-based input by using the mapping in both directions.

"""

import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter.scrolledtext import ScrolledText

DEFAULT_OUTPUT_FILE = r"world_quests_complete.json"
DEFAULT_MISSING_ENTRIES = r"missingQuestNameMappings.txt"


def normalize_quest_identifier(value):
    return value.strip().lower()


def build_name_to_id_map(id_to_name):
    name_to_id = {}
    normalized_name_to_id = {}
    for quest_id, quest_name in id_to_name.items():
        name_to_id[quest_name] = quest_id
        normalized_name_to_id[normalize_quest_identifier(quest_name)] = quest_id
    return name_to_id, normalized_name_to_id


def resolve_quest_identifier(
    value,
    region,
    id_to_name,
    name_to_id,
    normalized_name_to_id,
    missing_entries,
    missing_entries_seen,
):
    if value in id_to_name:
        return value, id_to_name[value]

    normalized_value = normalize_quest_identifier(value)
    if normalized_value in normalized_name_to_id:
        quest_id = normalized_name_to_id[normalized_value]
        return quest_id, id_to_name[quest_id]

    if value in name_to_id:
        quest_id = name_to_id[value]
        return quest_id, id_to_name[quest_id]

    warning = (
        f"WARNING: No quest ID found for '{value}' "
        f"(normalized: '{normalized_value}')"
    )
    print(warning)
    missing_key = (region, normalized_value)
    if missing_key not in missing_entries_seen:
        missing_entries_seen.add(missing_key)
        missing_entries.append(
            {
                "region": region,
                "normalized_id": normalized_value,
            }
        )

    return None, None


class QuestDataFixerApp:
    def __init__(self, root):
        self.root = root
        root.title("Quest Data Fixer")
        root.geometry("760x380")
        root.resizable(False, False)
        root.grid_columnconfigure(1, weight=1)

        self.completed_path_var = tk.StringVar()
        self.id_to_name_path_var = tk.StringVar()
        self.output_dir_var = tk.StringVar(value=os.getcwd())

        self._build_ui()
        self._set_status("Ready")

    def _build_ui(self):
        padx = 10
        pady = 8

        row = 0
        tk.Label(self.root, text="Completed quest data file:").grid(
            row=row, column=0, sticky="w", padx=padx, pady=pady
        )
        tk.Entry(
            self.root,
            textvariable=self.completed_path_var,
            width=42,
            state="readonly",
        ).grid(row=row, column=1, padx=padx, pady=pady, sticky="ew")
        tk.Button(
            self.root,
            text="Browse...",
            width=12,
            command=self._browse_completed_file,
        ).grid(row=row, column=2, padx=padx, pady=pady)

        row += 1
        tk.Label(self.root, text="ID-to-name mapping file:").grid(
            row=row, column=0, sticky="w", padx=padx, pady=pady
        )
        tk.Entry(
            self.root,
            textvariable=self.id_to_name_path_var,
            width=42,
            state="readonly",
        ).grid(row=row, column=1, padx=padx, pady=pady, sticky="ew")
        tk.Button(
            self.root,
            text="Browse...",
            width=12,
            command=self._browse_id_to_name_file,
        ).grid(row=row, column=2, padx=padx, pady=pady)

        row += 1
        tk.Label(self.root, text="Output folder:").grid(
            row=row, column=0, sticky="w", padx=padx, pady=pady
        )
        tk.Entry(
            self.root,
            textvariable=self.output_dir_var,
            width=42,
            state="readonly",
        ).grid(row=row, column=1, padx=padx, pady=pady, sticky="ew")
        tk.Button(
            self.root,
            text="Browse...",
            width=12,
            command=self._browse_output_folder,
        ).grid(row=row, column=2, padx=padx, pady=pady)

        row += 1
        tk.Label(self.root, text="Output files:", font=("TkDefaultFont", 10, "bold")).grid(
            row=row, column=0, sticky="nw", padx=padx, pady=(pady, 0)
        )
        output_files_text = (
            f"{DEFAULT_OUTPUT_FILE}\n"
            f"{DEFAULT_MISSING_ENTRIES}"
        )
        tk.Label(self.root, text=output_files_text, justify="left").grid(
            row=row, column=1, columnspan=2, sticky="w", padx=padx, pady=(pady, 0)
        )

        row += 1
        button_frame = tk.Frame(self.root)
        button_frame.grid(row=row, column=0, columnspan=3, pady=(15, 0))
        tk.Button(
            button_frame,
            text="Run",
            width=14,
            command=self._run,
        ).pack(side="left", padx=(0, 10))
        tk.Button(
            button_frame,
            text="Clear",
            width=14,
            command=self._clear_log,
        ).pack(side="left")

        row += 1
        tk.Label(self.root, text="Log output:").grid(
            row=row, column=0, sticky="nw", padx=padx, pady=(15, 0)
        )
        self.log_text = ScrolledText(self.root, width=78, height=9, state="disabled")
        self.log_text.grid(row=row, column=1, columnspan=2, padx=padx, pady=(15, 0))

        row += 1
        self.status_label = tk.Label(self.root, text="", anchor="w")
        self.status_label.grid(
            row=row,
            column=0,
            columnspan=3,
            sticky="we",
            padx=padx,
            pady=(8, 10),
        )

    def _browse_completed_file(self):
        self._browse_file(self.completed_path_var, "Select completedQuestData.json")

    def _browse_id_to_name_file(self):
        self._browse_file(self.id_to_name_path_var, "Select ID to name mapping JSON")

    def _browse_output_folder(self):
        folder = filedialog.askdirectory(
            parent=self.root,
            title="Select output folder",
            initialdir=self.output_dir_var.get() or os.getcwd(),
        )
        if folder:
            self.output_dir_var.set(folder)

    def _browse_file(self, target_var, title):
        file_path = filedialog.askopenfilename(
            parent=self.root,
            title=title,
            initialdir=os.path.dirname(target_var.get()) or os.getcwd(),
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if file_path:
            target_var.set(file_path)

    def _set_status(self, message):
        self.status_label.config(text=f"Status: {message}")

    def _append_log(self, message):
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"{message}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")
        self._set_status("Ready")

    def _run(self):
        completed_path = self.completed_path_var.get().strip()
        id_to_name_path = self.id_to_name_path_var.get().strip()
        output_dir = self.output_dir_var.get().strip() or os.getcwd()

        if not completed_path:
            messagebox.showerror("Missing file", "Please select a completed quest data file.")
            return
        if not id_to_name_path:
            messagebox.showerror("Missing file", "Please select an ID-to-name mapping file.")
            return
        if not os.path.isfile(completed_path):
            messagebox.showerror("File not found", f"Completed quest data file not found:\n{completed_path}")
            return
        if not os.path.isfile(id_to_name_path):
            messagebox.showerror("File not found", f"ID-to-name mapping file not found:\n{id_to_name_path}")
            return
        if not os.path.isdir(output_dir):
            messagebox.showerror("Directory not found", f"Output folder not found:\n{output_dir}")
            return

        self._clear_log()
        self._set_status("Processing...")
        self._append_log(f"Loading {completed_path}")
        self._append_log(f"Loading {id_to_name_path}")

        try:
            with open(completed_path, "r", encoding="utf-8") as f:
                completed = json.load(f)
            with open(id_to_name_path, "r", encoding="utf-8") as f:
                id_to_name = json.load(f)
        except Exception as exc:
            messagebox.showerror("Load failed", str(exc))
            self._set_status("Failed to load input files")
            self._append_log(f"ERROR: {exc}")
            return

        self._append_log("Building name-to-ID mapping...")
        name_to_id, normalized_name_to_id = build_name_to_id_map(id_to_name)

        missing_entries = []
        missing_entries_seen = set()
        flattened_full = []

        for region in completed:
            self._append_log(f"Processing region: {region}")
            region_data = completed[region]
            for quest_series, current_quest in region_data["series"].items():
                if any(isinstance(item, dict) for item in current_quest):
                    for act in current_quest:
                        subquests = act["subquests"]
                        for quest_value in subquests:
                            _, quest_name = resolve_quest_identifier(
                                quest_value,
                                region,
                                id_to_name,
                                name_to_id,
                                normalized_name_to_id,
                                missing_entries,
                                missing_entries_seen,
                            )
                            if quest_name is not None:
                                flattened_full.append(quest_name)
                else:
                    for quest_value in current_quest:
                        _, quest_name = resolve_quest_identifier(
                            quest_value,
                            region,
                            id_to_name,
                            name_to_id,
                            normalized_name_to_id,
                            missing_entries,
                            missing_entries_seen,
                        )
                        if quest_name is not None:
                            flattened_full.append(quest_name)

            single_quests = region_data["single"]
            for quest_value in single_quests:
                _, quest_name = resolve_quest_identifier(
                    quest_value,
                    region,
                    id_to_name,
                    name_to_id,
                    normalized_name_to_id,
                    missing_entries,
                    missing_entries_seen,
                )
                if quest_name is not None:
                    flattened_full.append(quest_name)

        output_path = os.path.join(output_dir, DEFAULT_OUTPUT_FILE)
        output_missing_path = os.path.join(output_dir, DEFAULT_MISSING_ENTRIES)
        os.makedirs(output_dir, exist_ok=True)

        self._append_log(f"Writing {output_path}")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(flattened_full, f, ensure_ascii=False, indent=4)

        self._append_log(f"Writing {output_missing_path}")
        with open(output_missing_path, "w", encoding="utf-8") as f:
            if not missing_entries:
                f.write("No missing quest name mappings found.\n")
            else:
                f.write("Missing quest name mappings\n")
                f.write("===========================\n\n")
                for entry in missing_entries:
                    f.write(
                        f"Region: {entry['region']} - entry: {entry['normalized_id']}\n"
                    )

        warning_message = ""
        output_filename = os.path.basename(output_path)
        missing_filename = os.path.basename(output_missing_path)
        if missing_entries:
            warning_message = (
                f"\nWARNING: Failed to convert {len(missing_entries)} quest identifier(s)."
                f" See missing mapping file:\n  {missing_filename}"
            )
            self._append_log(
                f"Conversion warnings written to {output_missing_path}"
            )

        summary = (
            f"Done.\nSaved:\n  {output_filename}\n"
            f"{warning_message}"
        )
        self._append_log(summary)
        self._set_status("Completed with warnings" if missing_entries else "Completed")
        messagebox.showinfo(
            "Quest data fixed",
            summary,
        )


def main():
    root = tk.Tk()
    QuestDataFixerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
            