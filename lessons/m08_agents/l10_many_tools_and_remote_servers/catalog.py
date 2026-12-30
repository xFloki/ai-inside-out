"""A hundred tools of an invented theme park, from ten servers with ten tools each, and 40 requests.

Only the descriptions matter here: nothing runs. Each request has one tool that does the job, and
often a neighbor that sounds just as good. ``a, b`` in a tool's last field are its arguments.
"""

from __future__ import annotations

SERVERS: dict[str, list[tuple[str, str, str]]] = {
    "calendar": [
        ("create_event", "Create an event in someone's calendar.", "title, start, end"),
        ("list_events", "List the events of a day or a week.", "start, end"),
        ("update_event", "Change the time, title or guests of an event.", "event_id, changes"),
        ("delete_event", "Delete an event from the calendar.", "event_id"),
        ("find_free_time", "Find a time when several people are free.", "people, minutes"),
        ("book_room", "Reserve a meeting room for a time slot.", "room, start, end"),
        ("answer_invitation", "Accept or decline an invitation to an event.", "event_id, answer"),
        ("set_working_hours", "Set the hours in which a person can be invited.", "person, hours"),
        ("share_calendar", "Let another person see a calendar.", "calendar, person"),
        ("list_holidays", "List the public holidays of a country.", "country, year"),
    ],
    "mail": [
        ("send", "Send an email to one or more addresses.", "to, subject, body"),
        ("search", "Search the mailbox for messages.", "query"),
        ("read", "Read one email with its attachments.", "message_id"),
        ("reply", "Reply to an email.", "message_id, body"),
        ("forward", "Forward an email to someone else.", "message_id, to"),
        ("archive", "Move an email out of the inbox.", "message_id"),
        ("create_draft", "Save an email without sending it.", "to, subject, body"),
        ("create_filter", "Create a rule that sorts new email by itself.", "condition, action"),
        ("set_auto_reply", "Answer every new email with a fixed text for some days.", "text, days"),
        ("unsubscribe", "Leave a mailing list.", "message_id"),
    ],
    "chat": [
        ("post_message", "Post a message in a team channel.", "channel, text"),
        ("send_direct_message", "Send a private message to one colleague.", "person, text"),
        ("search_messages", "Search the messages of all channels.", "query"),
        ("list_channels", "List the channels of the workspace.", ""),
        ("create_channel", "Create a new channel.", "name, members"),
        ("add_reaction", "Add an emoji to a message.", "message_id, emoji"),
        ("pin_message", "Keep a message at the top of its channel.", "message_id"),
        ("set_status", "Set your own status text.", "text, until"),
        ("start_call", "Start a voice call in a channel.", "channel"),
        ("mute_channel", "Stop the notifications of a channel.", "channel, until"),
    ],
    "files": [
        ("search", "Search documents by name or content.", "query"),
        ("read", "Read the text of a document.", "file_id"),
        ("create", "Create a new document.", "name, content"),
        ("update", "Replace the text of a document.", "file_id, content"),
        ("delete", "Move a document to the trash.", "file_id"),
        ("restore_version", "Bring back an earlier version of a document.", "file_id, version"),
        ("share", "Give a person or a group access to a document.", "file_id, person"),
        ("move", "Move a document to another folder.", "file_id, folder"),
        ("export_pdf", "Export a document as a PDF.", "file_id"),
        ("add_comment", "Write a comment on a document.", "file_id, text"),
    ],
    "helpdesk": [
        ("create_ticket", "Open a support ticket for a visitor.", "visitor, problem"),
        ("list_tickets", "List support tickets by state.", "state"),
        ("reply_ticket", "Answer a visitor in their ticket.", "ticket_id, text"),
        ("assign_ticket", "Give a ticket to a colleague.", "ticket_id, person"),
        ("close_ticket", "Close a ticket that is solved.", "ticket_id"),
        ("merge_tickets", "Join two tickets about the same problem.", "ticket_id, other_id"),
        ("set_priority", "Change how urgent a ticket is.", "ticket_id, priority"),
        ("log_lost_item", "Register an object that a visitor has lost.", "item, place, day"),
        ("search_lost_items", "Look for a lost object among those handed in.", "description"),
        ("satisfaction_report", "Show how visitors rated the support team.", "month"),
    ],
    "billing": [
        ("create_invoice", "Create an invoice for a customer.", "customer, lines"),
        ("send_invoice", "Send a finished invoice to its customer.", "invoice_id"),
        ("list_unpaid", "List invoices that are past their due date.", ""),
        ("record_payment", "Record that an invoice has been paid.", "invoice_id, amount"),
        ("refund", "Pay money back to a customer.", "payment_id, amount"),
        ("cancel_invoice", "Cancel an invoice with a credit note.", "invoice_id"),
        ("file_expense", "Hand in a receipt to get the money back.", "receipt, amount"),
        ("approve_expense", "Approve the expense of a colleague.", "expense_id"),
        ("revenue_report", "Show the income of a period.", "start, end"),
        ("exchange_rate", "Look up the rate between two currencies.", "from_currency, to_currency"),
    ],
    "tickets": [
        ("sell", "Sell entrance tickets for a day.", "day, adults, children"),
        ("check_availability", "Check how many entrance tickets are left for a day.", "day"),
        ("change_date", "Move an entrance ticket to another day.", "ticket_code, day"),
        ("cancel", "Cancel an entrance ticket.", "ticket_code"),
        ("validate", "Check if a ticket code is real and unused.", "ticket_code"),
        ("create_discount", "Create a discount code.", "code, percent, until"),
        ("sell_season_pass", "Sell a pass for the whole season.", "name, photo"),
        ("renew_season_pass", "Renew a season pass for another year.", "pass_id"),
        ("set_daily_limit", "Set how many visitors may enter on a day.", "day, limit"),
        ("visitor_count", "Show how many visitors are in the park now.", ""),
    ],
    "rides": [
        ("list_status", "Show which rides are open.", ""),
        ("close_ride", "Close a ride to visitors at once.", "ride, reason"),
        ("open_ride", "Open a ride to visitors again.", "ride"),
        ("waiting_time", "Show the waiting time of a ride.", "ride"),
        ("report_fault", "Report a technical problem of a ride.", "ride, problem"),
        ("schedule_inspection", "Plan a safety inspection of a ride.", "ride, day"),
        ("inspection_history", "List the past inspections of a ride.", "ride"),
        ("set_height_limit", "Set how tall a visitor must be for a ride.", "ride, centimeters"),
        ("reserve_fast_lane", "Reserve a place in the fast lane of a ride.", "ride, time"),
        ("order_part", "Order a spare part for a ride.", "ride, part"),
    ],
    "staff": [
        ("find_person", "Look up a colleague's team, role and phone.", "name"),
        ("list_shifts", "Show who works on a day.", "day"),
        ("swap_shift", "Exchange the shifts of two colleagues.", "person, other_person, day"),
        ("request_vacation", "Ask for days off.", "start, end"),
        ("report_sick", "Report that a colleague is ill today.", "person"),
        ("clock_in", "Record the start of a working day.", "person"),
        ("list_trainings", "List the courses for the staff.", ""),
        ("enroll_training", "Put a colleague on a course.", "person, course"),
        ("open_position", "Publish a job offer.", "role, team"),
        ("payslip", "Get the payslip of a month.", "person, month"),
    ],
    "kitchen": [
        ("stock_level", "Show how much of an ingredient is left.", "ingredient"),
        ("order_ingredients", "Order ingredients from a supplier.", "ingredient, amount"),
        ("add_dish", "Add a dish to the menu of a restaurant.", "restaurant, dish, price"),
        ("remove_dish", "Take a dish off the menu.", "restaurant, dish"),
        ("change_price", "Change the price of a dish.", "dish, price"),
        ("list_allergens", "List the allergens in a dish.", "dish"),
        ("book_table", "Reserve a table in a park restaurant.", "restaurant, time, people"),
        ("fridge_temperature", "Read the temperature of a fridge.", "fridge"),
        ("log_waste", "Record food that was thrown away.", "food, kilos"),
        ("sales_by_dish", "Show how often each dish was sold.", "start, end"),
    ],
}

# region: requests
REQUESTS: list[tuple[str, str]] = [
    # the words of the request are the words of the tool
    (
        "Book the Lighthouse meeting room on January 14, 2027 from 10:00 to 11:00.",
        "calendar_book_room",
    ),
    ("Which public holidays does Portugal have in 2027?", "calendar_list_holidays"),
    (
        "Save an email to lena@example.com with the subject Menu, but do not send it yet.",
        "mail_create_draft",
    ),
    ("Export the document F-88 as a PDF.", "files_export_pdf"),
    ("Merge ticket 512 with ticket 498, it is the same problem.", "helpdesk_merge_tickets"),
    ("How long is the waiting time for the Kraken?", "rides_waiting_time"),
    ("List the allergens in the seafood paella.", "kitchen_list_allergens"),
    (
        "Create a discount code FOG20 for 20 percent, valid until March 31.",
        "tickets_create_discount",
    ),
    ("What is the exchange rate from pounds to euros?", "billing_exchange_rate"),
    ("Show me the payslip of Ines for November.", "staff_payslip"),
    ("Order 40 kilos of flour from the supplier.", "kitchen_order_ingredients"),
    ("Close ticket 533, the problem is solved.", "helpdesk_close_ticket"),
    # there is a neighbor that sounds as good
    ("Tell everyone in the kitchen channel that the freezer works again.", "chat_post_message"),
    (
        "Write to Omar privately that his locker key is at the front desk.",
        "chat_send_direct_message",
    ),
    (
        "A family wants to come on Saturday and not on Friday. Their entrance ticket is T-4471.",
        "tickets_change_date",
    ),
    ("Reserve a table for six at the Salty Anchor at 13:30.", "kitchen_book_table"),
    ("A visitor paid twice for lunch. Give 24 euros back, the payment is P-310.", "billing_refund"),
    ("Is the code T-9020 a real entrance ticket that nobody has used?", "tickets_validate"),
    ("Do we still have entrance tickets for August 15?", "tickets_check_availability"),
    ("Bring back version 3 of the document F-12.", "files_restore_version"),
    ("Pavel wants to take the first aid course. Put him on it.", "staff_enroll_training"),
    ("Let Marta see the document F-31.", "files_share"),
    ("The Hansen company has paid invoice 2041, 1,250 euros.", "billing_record_payment"),
    ("Find half an hour next week when Ana, Tom and Yuki can all meet.", "calendar_find_free_time"),
    (
        "The brakes of the Ghost Tram make a strange noise. Let the technicians know.",
        "rides_report_fault",
    ),
    ("Ticket 540 should go to Bruno.", "helpdesk_assign_ticket"),
    ("Take the fish soup off the menu of the Salty Anchor.", "kitchen_remove_dish"),
    (
        "I bought screws for the park with my own money. Here is receipt R-7, 18 euros.",
        "billing_file_expense",
    ),
    # none of the words of the request are in the tool
    ("Nobody may get on the Kraken from this minute on, there is lightning.", "rides_close_ride"),
    ("Jonas has a fever and stays at home.", "staff_report_sick"),
    ("How crowded is it out there right now?", "tickets_visitor_count"),
    (
        "A girl left her blue backpack somewhere near the carousel yesterday. Did it turn up?",
        "helpdesk_search_lost_items",
    ),
    ("I am away until Monday. Whoever writes to me should know that.", "mail_set_auto_reply"),
    ("Who owes us money for longer than agreed?", "billing_list_unpaid"),
    ("We had to put 12 kilos of old salad in the bin.", "kitchen_log_waste"),
    (
        "How tall must a child be? Make it 120 cm for the Ghost Tram from now on.",
        "rides_set_height_limit",
    ),
    ("I would like to be off from July 6 to July 17.", "staff_request_vacation"),
    ("We are looking for two new lifeguards. Put it on our careers page.", "staff_open_position"),
    ("This newsletter, message M-77, is annoying. Never again.", "mail_unsubscribe"),
    ("What did people eat most in our restaurants from May 1 to May 31?", "kitchen_sales_by_dish"),
]
# endregion


def tool(server: str, name: str, description: str, args: str) -> dict:
    names = [a.strip() for a in args.split(",") if a.strip()]
    return {
        "type": "function",
        "function": {
            "name": f"{server}_{name}",
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {a: {"type": "string"} for a in names},
                "required": names,
            },
        },
    }


CATALOG = {server: [tool(server, *row) for row in rows] for server, rows in SERVERS.items()}
TOOLS = [t for tools in CATALOG.values() for t in tools]


def server_of(tool_name: str) -> str:
    return tool_name.split("_")[0]


def listed(request_tool: str, servers: int) -> list[dict]:
    """The tools of ``servers`` servers in a row, in blocks, among them the one that is needed."""
    order = list(CATALOG)
    block = order.index(server_of(request_tool)) // servers * servers
    return [t for server in order[block : block + servers] for t in CATALOG[server]]
