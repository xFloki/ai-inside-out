package aiinsideout.m14_java_ai.l04_mcp_server;

import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/** The auction house of an invented game: ordinary Java that knows nothing about MCP. */
public class AuctionHouse {
  public record Price(String item, int quantity, int gold) {}

  public record Items(List<String> items) {}

  /** Gold for one. */
  private static final Map<String, Integer> PRICES =
      new TreeMap<>(Map.of("iron bar", 4, "ice core", 45, "oak log", 1));

  // region: methods
  @Expose("Today's total price in gold for some units of an item.")
  public Price auctionPrice(
      @Expose("Singular and lower case, for example oak log") String item,
      @Expose("How many to buy, 1 or more") int quantity) {
    Integer gold = PRICES.get(item);
    if (gold == null) {
      throw new ToolError(
          "No item called " + item + ". Items: " + String.join(", ", PRICES.keySet()) + ".");
    }
    if (quantity < 1) {
      throw new ToolError("quantity must be 1 or more, but got " + quantity + ".");
    }
    return new Price(item, quantity, Math.multiplyExact(quantity, gold));
  }

  /** Not exposed, so no client can see it or call it. */
  public void closeForMaintenance() {
    throw new UnsupportedOperationException("only the game's staff may do this");
  }
  // endregion

  @Expose("The items that cost at most this much gold each.")
  public Items itemsUpTo(@Expose("Gold for one unit") int gold) {
    return new Items(PRICES.keySet().stream().filter(item -> PRICES.get(item) <= gold).toList());
  }
}
