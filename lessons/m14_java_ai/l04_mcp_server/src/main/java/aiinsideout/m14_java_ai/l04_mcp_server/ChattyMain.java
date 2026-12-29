package aiinsideout.m14_java_ai.l04_mcp_server;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;

/**
 * The mistake this lesson warns about: a tool with a leftover print. The argument picks the kind:
 * "println" and "print" write between the messages; "guarded" prints too, but moves System.out out
 * of the way first, as {@link Main} does.
 */
public final class ChattyMain {
  private ChattyMain() {}

  public static final class ChattyAuctionHouse extends AuctionHouse {
    private final boolean endTheLine;

    ChattyAuctionHouse(boolean endTheLine) {
      this.endTheLine = endTheLine;
    }

    @Override
    @Expose("Today's total price in gold for some units of an item.")
    public Price auctionPrice(
        @Expose("Singular and lower case, for example oak log") String item,
        @Expose("How many to buy, 1 or more") int quantity) {
      System.out.print("Looking up " + item + "..." + (endTheLine ? "\n" : ""));
      return super.auctionPrice(item, quantity);
    }
  }

  static McpServer server(String mode) {
    return new McpServer(new JavaTools(new ChattyAuctionHouse(!mode.equals("print"))));
  }

  public static void main(String[] args) throws IOException {
    var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
    var out = new PrintStream(System.out, false, StandardCharsets.UTF_8);
    if (args[0].equals("guarded")) {
      System.setOut(System.err);
    }
    server(args[0]).serve(in, out);
  }
}
