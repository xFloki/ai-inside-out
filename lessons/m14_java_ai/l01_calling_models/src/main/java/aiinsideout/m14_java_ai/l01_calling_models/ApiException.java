package aiinsideout.m14_java_ai.l01_calling_models;

/** The API answered with an error status, or a stream broke off with an {@code error} event. */
public final class ApiException extends RuntimeException {
  private static final long serialVersionUID = 1L;

  private final int status;
  private final String type;

  public ApiException(int status, String type, String message) {
    super(status + " " + type + ": " + message);
    this.status = status;
    this.type = type;
  }

  /** The HTTP status: 400, 401, 429, 529 …, or 200 when the error arrived inside a stream. */
  public int status() {
    return status;
  }

  /** The API's own name for the error: {@code invalid_request_error}, {@code rate_limit_error} … */
  public String type() {
    return type;
  }
}
