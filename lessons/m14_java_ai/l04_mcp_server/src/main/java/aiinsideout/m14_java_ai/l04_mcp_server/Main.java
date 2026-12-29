package aiinsideout.m14_java_ai.l04_mcp_server;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;

/** The program a client starts. Its standard input and output are the connection. */
public final class Main {
  private Main() {}

  // region: main
  public static void main(String[] args) throws IOException {
    var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
    var out = new PrintStream(System.out, false, StandardCharsets.UTF_8);
    System.setOut(System.err); // from here on, println writes to the log
    new McpServer(new JavaTools(new AuctionHouse())).serve(in, out);
  }
  // endregion
}
