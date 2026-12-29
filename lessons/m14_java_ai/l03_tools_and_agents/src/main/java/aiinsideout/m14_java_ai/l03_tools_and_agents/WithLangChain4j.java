package aiinsideout.m14_java_ai.l03_tools_and_agents;

import dev.langchain4j.agent.tool.P;
import dev.langchain4j.agent.tool.Tool;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.service.AiServices;

/** The same agent with LangChain4j ({@code dev.langchain4j:langchain4j}). */
final class WithLangChain4j {
  private WithLangChain4j() {}

  // region: tools
  static final class GameTools {
    @Tool(name = "find_recipe", value = "The materials needed to craft one item.")
    Game.Recipe findRecipe(@P(name = "item", value = "What to craft") String item) {
      return Game.recipe(item);
    }

    @Tool(name = "count_item", value = "How many of an item a player carries.")
    Game.Count countItem(
        @P(name = "player", value = "The player's name") String player,
        @P(name = "item", value = "Singular and lower case") String item) {
      return Game.count(player, item);
    }

    @Tool(name = "auction_price", value = "Today's total price in gold.")
    Game.Price auctionPrice(
        @P(name = "item", value = "Singular and lower case") String item,
        @P(name = "quantity", value = "How many to buy") int quantity) {
      return Game.price(item, quantity);
    }
  }

  interface Helper {
    String answer(String question);
  }

  static Helper helper(ChatModel chat, int maxRoundTrips) {
    return AiServices.builder(Helper.class)
        .chatModel(chat)
        .systemMessage(Game.SYSTEM)
        .tools(new GameTools())
        .maxToolCallingRoundTrips(maxRoundTrips)
        .build();
  }
  // endregion
}
