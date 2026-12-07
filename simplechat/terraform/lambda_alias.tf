# Stable Lambda version and canary routing

resource "aws_lambda_alias" "live" {
  name             = "live"
  description      = "Stable and canary routing"
  function_name    = aws_lambda_function.chat.function_name
  function_version = coalesce(var.stable_version, aws_lambda_function.chat.version)

  dynamic "routing_config" {
    for_each = var.canary_weight > 0 ? [1] : []

    content {
      additional_version_weights = {
        (aws_lambda_function.chat.version) = var.canary_weight
      }
    }
  }

  lifecycle {
    precondition {
      condition = var.canary_weight == 0 || (
        var.stable_version != null &&
        var.stable_version != aws_lambda_function.chat.version
      )
      error_message = "Canary routing requires different stable and latest versions."
    }
  }
}
