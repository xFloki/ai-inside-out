package aiinsideout.m14_java_ai.l03_tools_and_agents;

import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;

/** The same agent with Spring AI ({@code org.springframework.ai:spring-ai-client-chat}). */
final class WithSpringAi {
  private WithSpringAi() {}

  // region: tools
  static final class GameTools {
    @Tool(name = "find_recipe", description = "The materials needed to craft one item.")
    Game.Recipe findRecipe(@ToolParam(description = "What to craft") String item) {
      return Game.recipe(item);
    }

    @Tool(name = "count_item", description = "How many of an item a player carries.")
    Game.Count countItem(
        @ToolParam(description = "The player's name") String player,
        @ToolParam(description = "Singular and lower case") String item) {
      return Game.count(player, item);
    }

    @Tool(name = "auction_price", description = "Today's total price in gold.")
    Game.Price auctionPrice(
        @ToolParam(description = "Singular and lower case") String item,
        @ToolParam(description = "How many to buy") int quantity) {
      return Game.price(item, quantity);
    }
  }

  static String ask(ChatModel chat, String question) {
    return ChatClient.create(chat)
        .prompt()
        .system(Game.SYSTEM)
        .tools(new GameTools())
        .user(question)
        .call()
        .content();
  }
  // endregion
}
