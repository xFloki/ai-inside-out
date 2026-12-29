package aiinsideout.m14_java_ai.l04_mcp_server;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.io.StringReader;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Map;

/** Sends our server a few lines by hand, then lets the official client start it and call a tool. */
public final class Demo {
  private Demo() {}

  public static void main(String[] args) throws IOException {
    var server = new McpServer(new JavaTools(new AuctionHouse()));
    for (Messages.Message message : Messages.all()) {
      var written = new ByteArrayOutputStream();
      server.serve(
          new BufferedReader(new StringReader(message.line())),
          new PrintStream(written, false, StandardCharsets.UTF_8));
      String answer = written.toString(StandardCharsets.UTF_8).strip();
      System.out.println("client: " + message.line());
      System.out.println("server: " + (answer.isEmpty() ? "(nothing)" : answer) + "\n");
    }

    var result =
        WithSdkClient.call(
            WithSdkClient.command(Main.class),
            "auctionPrice",
            Map.of("item", "ice core", "quantity", 2),
            Duration.ofSeconds(20));
    System.out.println("The official SDK's client got: " + result.structuredContent());
  }
}
