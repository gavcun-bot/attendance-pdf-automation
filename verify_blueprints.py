"""Check the published Make blueprint mappings offline (Python 3.9+)."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "blueprints"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(name):
    blueprint = json.loads((ROOT / name).read_text())
    seen = {}
    for module in blueprint["flow"]:
        module_id = module["id"]
        require(module_id not in seen, f"Duplicate module ID {module_id}")
        # A module expression may contain nested functions or several references.
        config = json.dumps([module["mapper"], module.get("filter")])
        for expression in re.findall(r"{{(.*?)}}", config):
            for source in re.findall(r"(?<![\w.])(\d+)\.", expression):
                require(int(source) in seen, f"Forward or missing reference {source} in {name}")
        params = module["parameters"]
        require(not ({"account", "__IMTCONN__"} & params.keys()), f"Bound connection in {name}")
        if "feeder" in params:
            require(params["feeder"] in seen, f"Unknown aggregator source in {name}")
        seen[module_id] = module
    return seen


def clauses(module):
    groups = module["filter"]["conditions"]
    require(len(groups) == 1, "Expected one AND group")
    return {(item["a"], item["o"], item.get("b")) for item in groups[0]}


def main():
    wed = load("wednesday-reminder.json")
    fri = load("friday-pdf-reply.json")
    require(len(wed) == 3 and len(fri) == 9, "Unexpected module count")
    heading = wed[5]["mapper"]["subject"]
    sender = wed[5]["mapper"]["from"]
    file_id = "REPLACE_WITH_SPREADSHEET_ID"
    require(sender == "coordinator@example.invalid", "Unexpected example sender")
    require(wed[5]["mapper"]["bcc"] == ["archive@example.invalid"], "Missing archive copy")
    require(file_id in wed[5]["mapper"]["text"], "Missing reminder link placeholder")
    for module in (wed[3], fri[8], fri[9]):
        mapper = module["mapper"]
        require((mapper["spreadsheetId"], mapper["sheetId"], mapper["cell"]) ==
                (file_id, "Schedule", "A1"), "Unexpected Google Sheets target")
    for module in (wed[4], fri[10], fri[12]):
        require(module["mapper"]["file"] == file_id, "Unexpected Google Drive file")
    require(all(value == heading for value in [
        wed[3]["mapper"]["value"], wed[4]["mapper"]["title"], fri[8]["mapper"]["value"],
        fri[10]["mapper"]["title"], fri[2]["mapper"]["subject"],
    ]), "Inconsistent week heading")
    require(fri[2]["mapper"]["from"] == sender, "Incoming/outgoing sender mismatch")
    limit = fri[2]["mapper"]["maxResults"]
    require(("{{length(3.array)}}", "number:less", limit) in clauses(fri[6]),
            "Missing search saturation guard")
    require({
        ("{{6.subject}}", "text:equal", heading), ("{{6.sender}}", "text:equal", sender),
        ("{{6.inReplyTo}}", "notexist", None), ("{{6.references}}", "notexist", None),
    } <= clauses(fri[7]), "Incomplete original-message check")
    require(("{{length(7.array)}}", "number:equal", "1") in clauses(fri[8]),
            "Missing unique-original guard")
    require(("{{9.value}}", "text:equal", heading) in clauses(fri[10]),
            "Missing sheet readback guard")
    require(fri[12]["mapper"]["formatSpreadsheets"] == "application/pdf", "Unexpected export format")
    message_id = "{{7.array[1].messageId}}"
    send = fri[5]["mapper"]
    require(send["inReplyTo"] == message_id and send["references"] == [message_id],
            "Reply headers do not point to the original")
    require(send["subject"] == "RE: " + heading, "Unexpected reply subject")
    require(send["attachments"][0]["data"] == "{{12.data}}", "Unexpected attachment mapping")
    require({
        ("{{length(12.data)}}", "number:greater", "0"),
        ("{{toString(12.data)}}", "text:startwith", "%PDF-"),
        (message_id, "text:pattern", "^<[^<>]+@[^<>]+>$"),
    } <= clauses(fri[5]), "Incomplete PDF or message-id guard")
    print("Validated both scenarios, including their 12 modules and thread, sheet and PDF checks.")


if __name__ == "__main__":
    main()
