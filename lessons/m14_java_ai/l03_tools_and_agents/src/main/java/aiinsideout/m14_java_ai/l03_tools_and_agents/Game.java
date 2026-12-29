package aiinsideout.m14_java_ai.l03_tools_and_agents;

import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/** A tiny game: two players with bags, one recipe and an auction house. All of it is made up. */
final class Game {
  static final String SYSTEM =
      "You help players of a fantasy game. Look facts up with the tools. Do not guess them.";

  // region: records
  record FindRecipe(
      @Describe("What to craft, for example Oak Bow") String item) {}

  record CountItem(
      @Describe("The player's name") String player,
      @Describe("Singular and lower case, for example oak log") String item) {}

  record AuctionPrice(
      @Describe("Singular and lower case, for example oak log") String item,
      @Describe("How many to buy, 1 or more") int quantity) {}

  // endregion

  record Recipe(String item, Map<String, Integer> needs) {}

  record Count(String player, String item, int count) {}

  record Price(String item, int quantity, int gold) {}

  private static final Map<String, Recipe> RECIPES =
      Map.of(
          "Frostblade",
          new Recipe("Frostblade", new TreeMap<>(Map.of("iron bar", 3, "ice core", 2))));
  private static final Map<String, Map<String, Integer>> BAGS =
      Map.of("Ada", Map.of("iron bar", 5, "oak log", 12), "Bram", Map.of("ice core", 1));

  /** Gold for one. */
  private static final Map<String, Integer> PRICES =
      new TreeMap<>(Map.of("iron bar", 4, "ice core", 45, "oak log", 1));

  // region: toolbox
  static Toolbox toolbox() {
    return new Toolbox(
        List.of(
            new Tool<>(
                "find_recipe",
                "The materials needed to craft one item.",
                FindRecipe.class,
                a -> recipe(a.item())),
            new Tool<>(
                "count_item",
                "How many of an item a player carries.",
                CountItem.class,
                a -> count(a.player(), a.item())),
            new Tool<>(
                "auction_price",
                "Today's total price in gold for some units of an item.",
                AuctionPrice.class,
                a -> price(a.item(), a.quantity()))));
  }

  // endregion

  static Recipe recipe(String item) {
    Recipe recipe = RECIPES.get(item);
    if (recipe == null) {
      throw new ToolError("No recipe for " + item + ". Recipes: Frostblade.");
    }
    return recipe;
  }

  static Count count(String player, String item) {
    Map<String, Integer> bag = BAGS.get(player);
    if (bag == null) {
      throw new ToolError("No player called " + player + ". Players: Ada, Bram.");
    }
    knownItem(item);
    return new Count(player, item, bag.getOrDefault(item, 0));
  }

  static Price price(String item, int quantity) {
    knownItem(item);
    if (quantity < 1) {
      throw new ToolError("quantity must be 1 or more, but got " + quantity + ".");
    }
    if (quantity > 10_000) { // also keeps the product far from the largest int
      throw new ToolError("quantity must be 10000 or less, but got " + quantity + ".");
    }
    return new Price(item, quantity, quantity * PRICES.get(item));
  }

  // region: errors
  private static void knownItem(String item) {
    if (!PRICES.containsKey(item)) {
      throw new ToolError(
          "No item called " + item + ". Items: " + String.join(", ", PRICES.keySet()) + ".");
    }
  }

  // endregion

  private Game() {}
}
