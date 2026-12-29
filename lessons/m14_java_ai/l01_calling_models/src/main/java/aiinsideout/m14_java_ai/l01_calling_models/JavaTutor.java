package aiinsideout.m14_java_ai.l01_calling_models;

import aiinsideout.common.ScriptedModelServer.Reply;
import com.fasterxml.jackson.databind.JsonNode;
import java.util.List;

/**
 * The scripted stand-in for the model in this lesson's tests and export.
 *
 * <p>It is a lookup table with one honest property of a real model: it can only use what is in
 * the request. Questions two and three say "them" and "one", so the answer depends on whether the
 * earlier turns were sent along.
 */
public final class JavaTutor {
  private JavaTutor() {}

  public static final String SYSTEM =
      "You are a concise Java tutor. Answer in one or two sentences.";

  /** The three questions of the lesson's conversation, in order. */
  public static final List<String> QUESTIONS =
      List.of(
          "What is a virtual thread?",
          "Which Java version made them final?",
          "Show me one line that starts one.");

  /** Decides the reply from the request body, as a {@code ScriptedModelServer.Script}. */
  public static Reply reply(JsonNode request) {
    JsonNode messages = request.path("messages");
    String question = text(messages.get(messages.size() - 1).path("content"));
    StringBuilder earlier = new StringBuilder();
    for (int i = 0; i < messages.size() - 1; i++) {
      earlier.append(text(messages.get(i).path("content"))).append('\n');
    }
    boolean knowsTheTopic = earlier.toString().contains("virtual thread");

    if (question.equals(QUESTIONS.get(0))) {
      return Reply.text(
          "A virtual thread is a lightweight thread that the JVM schedules onto a small pool of"
              + " operating-system threads, so one program can run millions of them.");
    }
    if (question.equals(QUESTIONS.get(1))) {
      return Reply.text(
          knowsTheTopic
              ? "Java 21 made virtual threads a final feature, through JEP 444."
              : "I can't tell what \"them\" refers to. This request contains only one message.");
    }
    if (question.equals(QUESTIONS.get(2))) {
      return Reply.text(
          knowsTheTopic
              ? "Thread.ofVirtual().start(() -> System.out.println(\"hello\"));"
              : "One what? This request contains only one message, so \"one\" has nothing to"
                  + " point at.");
    }
    return Reply.text("This scripted tutor only knows the three questions of the lesson.");
  }

  /** The text of a message, whether its content is a string or a list of blocks. */
  static String text(JsonNode content) {
    if (content.isTextual()) {
      return content.asText();
    }
    StringBuilder text = new StringBuilder();
    for (JsonNode block : content) {
      text.append(block.path("text").asText(""));
    }
    return text.toString();
  }
}
