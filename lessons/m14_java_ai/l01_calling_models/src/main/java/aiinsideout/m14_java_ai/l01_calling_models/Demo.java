package aiinsideout.m14_java_ai.l01_calling_models;

import aiinsideout.common.ScriptedModelServer;
import java.net.URI;

/**
 * Runs the lesson's three-turn conversation and prints it.
 *
 * <p>Without an API key it talks to the scripted server, so it works offline. With {@code
 * ANTHROPIC_API_KEY} set it sends the same requests to the real API.
 */
public final class Demo {
  private Demo() {}

  public static void main(String[] args) {
    String apiKey = System.getenv("ANTHROPIC_API_KEY");
    if (apiKey != null && !apiKey.isBlank()) {
      System.out.println("Talking to api.anthropic.com as " + WithSdk.MODEL + "\n");
      converse(new MessagesClient(URI.create("https://api.anthropic.com"), apiKey, WithSdk.MODEL));
      return;
    }
    try (ScriptedModelServer server = ScriptedModelServer.start(JavaTutor::reply)) {
      System.out.println("No ANTHROPIC_API_KEY: talking to the scripted server at " + server.baseUrl() + "\n");
      converse(new MessagesClient(server.baseUrl(), "none", WithSdk.MODEL));
      System.out.println("Requests sent: " + server.exchanges().size());
    }
  }

  private static void converse(MessagesClient client) {
    Conversation conversation = new Conversation(client, JavaTutor.SYSTEM);
    for (String question : JavaTutor.QUESTIONS) {
      System.out.println("you    > " + question);
      System.out.println("model  > " + conversation.say(question));
    }
    System.out.println();
    System.out.print("stream > ");
    MessagesClient.Response reply =
        client.stream(JavaTutor.SYSTEM, conversation.history().subList(0, 1), piece -> System.out.print("[" + piece + "]"));
    System.out.println("\n         stop_reason=" + reply.stopReason() + ", " + reply.usage());
  }
}
