package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import aiinsideout.common.ScriptedModelServer.Reply;
import com.fasterxml.jackson.databind.JsonNode;
import java.util.List;

/**
 * The scripted stand-in for the model. It does the one thing this lesson needs from a model: when
 * the sentence with the answer is in the prompt, it answers; when it is not, it says so. The
 * answers are written by hand.
 */
public final class RunbookReader {
  private RunbookReader() {}

  /**
   * A question about the runbook.
   *
   * @param section the title of the section with the answer, or null when no section has it
   * @param evidence the words of that section that answer the question
   */
  public record Question(String text, String section, String evidence, String answer) {}

  static final String NOT_FOUND = "The runbook excerpts I was given do not say.";

  static final List<Question> QUESTIONS =
      List.of(
          new Question(
              "How do I undo a bad release?",
              "Rolling back",
              "Run `larkctl undo`",
              "Run `larkctl undo`. It takes about 90 seconds and does not revert database migrations."),
          new Question(
              "What does LK-207 mean?",
              "Error LK-207",
              "LK-207 means that a request waited 3 seconds",
              "A request waited 3 seconds for a database connection and got none. Usually a slow report query is holding one."),
          new Question(
              "The service ran out of RAM. Where do I find a snapshot?",
              "Memory",
              "the JVM writes a dump to /var/dumps",
              "In /var/dumps. Copy it within a day, because the disk is cleaned every night."),
          new Question(
              "How far back can I read what the service wrote?",
              "Logs",
              "Logs are kept for 30 days",
              "30 days: that is how long logs are kept."),
          new Question(
              "What happens to a purchase when the card company is down?",
              "Payment provider",
              "the order stays in state PENDING",
              "The order stays PENDING, and a job tries it again every 10 minutes."),
          new Question(
              "Who do I wake up at 3 in the morning?",
              "On-call",
              "page the person on duty first",
              "The person on duty first, then Noor Haddad."),
          new Question(
              "How many calls can one client make?",
              "Rate limits",
              "A customer may send 50 requests per second",
              "50 requests per second. Above that the answer is 429."),
          new Question("What is the office Wi-Fi password?", null, null, null));

  static Reply reply(JsonNode request) {
    String prompt = request.path("messages").toString();
    for (Question question : QUESTIONS) {
      if (question.evidence() != null
          && prompt.contains(question.text())
          && prompt.contains(question.evidence())) {
        return Reply.text(question.answer());
      }
    }
    return Reply.text(NOT_FOUND);
  }
}
