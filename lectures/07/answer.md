# 第7回 演習・宿題

実施日：2026年12月7日

## 演習

AWS SSOによる認証、Bedrockへの疎通確認、
S3バックエンドの構築、フロントエンドのビルドを行い、
Terraformを使用してLLMチャットアプリをデプロイした。

### Terraform plan

Plan: 36 to add, 0 to change, 0 to destroy.

### Terraform apply

Apply complete! Resources: 36 added, 0 changed, 0 destroyed.

CloudFront Distribution ID: EEC6LZA4G6KAL

### 動作確認

Webアプリにログインし、Amazon Nova Liteによる
回答生成を確認した。

未認証状態でAPIにアクセスした結果：

HTTP/2 401

また、デプロイ後にterraform planを再実行し、
実際のAWS環境とTerraformの構成が一致することを確認した。

No changes. Your infrastructure matches the configuration.

## 宿題

### 到達レベル

発展2-1のBlue環境の構築および
Greenのカナリアリリースのplan作成まで実施した。

## 基礎

### 動作

以下の質問をWebアプリから送信した。

「AIエージェントと通常のLLMの違いを、
具体例を含めて200文字程度で説明してください。」

| 項目 | 実測結果 |
|---|---|
| 実行日時 | 2026年12月7日 16:10 JST |
| モデル | us.amazon.nova-lite-v1:0 |
| 入力トークン数 | 26 |
| 出力トークン数 | 171 |
| 合計トークン数 | 197 |
| Lambda Duration | 3257.12 ms |
| Billed Duration | 3592 ms |
| Init Duration | 334.77 ms |
| 最大メモリ使用量 | 90 MB / 128 MB |
| 生成終了理由 | end_turn |

### 公開範囲

Web画面はCloudFrontを通じて公開されているが、
チャット機能の利用にはCognitoによる認証が必要である。
サインアップはできず、事前登録されたユーザーのみ利用できる。
S3への直接のパブリックアクセスは制限されている。

未認証状態でAPIにアクセスするとHTTP 401が返された。

### 構成

| AWSサービス | 主なリソース・役割 |
|---|---|
| S3 | aws_s3_bucket.website：画面ファイルの保存 |
| CloudFront | aws_cloudfront_distribution.website：画面の配信 |
| Cognito | aws_cognito_user_pool.chatbot：認証 |
| API Gateway | aws_api_gateway_rest_api.chatbot：APIの提供 |
| Lambda | aws_lambda_function.chat：リクエスト処理 |
| Bedrock | LambdaからのLLM推論 |
| IAM | aws_iam_role.chat_lambda：アクセス権限 |
| CloudWatch Logs | aws_cloudwatch_log_group.chat_lambda：ログ管理 |

Terraformの管理対象リソース数は36であった。
Terraform stateは別途構築したS3バックエンドで管理した。

### 月額費用の試算

利用者100人が1日10回、月20日利用すると仮定する。

月間リクエスト数：
100 × 10 × 20 = 20,000回

Nova Liteの推論単価を以下のように設定する。

- 入力：0.06 USD / 100万トークン
- 出力：0.24 USD / 100万トークン

実測した入力26トークン、出力171トークンから、

20,000 × (26 × 0.06 + 171 × 0.24) / 1,000,000
= 0.852 USD/月

と試算した。

単価は2025年5月21日時点のAWS公式料金解説に基づく。
無料利用枠の適用前の推論費用であり、
その他のAWSサービスの料金は含まない。

参考：
https://aws.amazon.com/bedrock/pricing/
https://aws.amazon.com/blogs/machine-learning/effective-cost-optimization-strategies-for-amazon-bedrock/

会話を継続した際には、入力トークン数が
26、227、456と増加した。
会話履歴の長さも推論費用に影響すると考えられる。

## 実装

### 変更内容

モデルの軽量化による応答速度、回答品質、
推論費用への影響を確認するため、
terraform.tfvarsのmodel_idを変更した。

変更前：us.amazon.nova-lite-v1:0
変更後：us.amazon.nova-micro-v1:0

### Terraform plan・apply

Plan: 0 to add, 1 to change, 0 to destroy.

Lambdaの環境変数MODEL_IDのみが更新対象となった。

Apply complete! Resources: 0 added, 1 changed, 0 destroyed.

Lambdaの更新は8秒で完了した。

### 変更前後の比較

同じ質問を会話履歴のない状態で送信した。

| 評価項目 | Nova Lite | Nova Micro |
|---|---:|---:|
| 入力トークン数 | 26 | 26 |
| 出力トークン数 | 171 | 141 |
| 合計トークン数 | 197 | 167 |
| Duration (ms) | 3257.12 | 809.09 |
| Init Duration (ms) | 334.77 | なし |
| 最大メモリ使用量 (MB) | 90 | 90 |
| 生成終了理由 | end_turn | end_turn |
| 月額推論費用（試算） | 0.852 USD | 0.413 USD |

Nova Microの費用は入力0.035 USD/100万トークン、
出力0.14 USD/100万トークンとして算出した。

両モデルとも具体例を含む回答を生成した。
Nova Microでは出力トークン数が17.5%減少し、
推論費用の試算値が51.5%減少した。

実行時間も短縮したが、コールドスタート条件が異なり、
測定回数も少ないため、モデル固有の性能差とは断定できない。

また、別の質問ではNova Microの出力が512トークンに達し、
stopReasonがmax_tokensとなって回答が途中で終了した。

この結果から、APIの正常応答だけでなく、
生成終了理由や回答内容も確認する必要があると分かった。

### 復元

model_idをNova Liteに戻して再デプロイした。

Apply complete! Resources: 0 added, 1 changed, 0 destroyed.

Terraform outputとLambdaの環境変数が一致し、
terraform planでNo changesとなることを確認した。

## 発展1

### 接続先の変更

Amazon BedrockからGoogle Gemini APIへ変更した。

使用モデル：gemini-3.5-flash-lite

Codespacesからcurlによる最小のAPIリクエストを送信し、
HTTP 200、入力9トークン、出力37トークン、
finishReasonがSTOPとなることを確認した。

### API仕様と実装

| 項目 | Bedrock | Gemini API |
|---|---|---|
| 認証 | IAM | APIキー |
| 呼び出し方法 | boto3 | HTTPS POST |
| メッセージ | messages | contents |
| 本文 | content | parts |
| AIのロール | assistant | model |
| 生成設定 | inferenceConfig | generationConfig |
| 最大出力 | maxTokens | maxOutputTokens |
| 使用量 | usage | usageMetadata |
| 終了理由 | stopReason | finishReason |

index.pyを変更し、urllib.requestを用いて
Gemini APIを呼び出す処理を実装した。

会話履歴のassistantロールをmodelに変換し、
レスポンスは既存のWebアプリと互換性のある形式に変換した。

APIキーはAWS Secrets Managerに保存した。
Lambdaには対象のシークレットに限定した
secretsmanager:GetSecretValue権限を付与した。

APIキーそのものはコードやTerraform stateに保存せず、
Lambdaの実行環境内でキャッシュする構成とした。

### Terraform plan・apply

Plan: 1 to add, 1 to change, 0 to destroy.

Apply complete! Resources: 1 added, 1 changed, 0 destroyed.

Gemini用IAMポリシーを追加し、
Lambdaのコードと環境変数を変更した。

### 動作確認

| 評価項目 | 初回 | 会話継続時 |
|---|---:|---:|
| 入力トークン数 | 25 | 195 |
| 出力トークン数 | 145 | 134 |
| 合計トークン数 | 170 | 329 |
| Duration (ms) | 3639.92 | 798.45 |
| Init Duration (ms) | 330.14 | なし |
| 最大メモリ使用量 (MB) | 91 | 91 |
| finishReason | STOP | STOP |

Gemini APIによる推論と、
会話履歴を含むリクエストの正常終了を確認した。

未認証アクセスに対してもHTTP 401が返され、
既存の認証機能が維持されていることを確認した。

### 観測した失敗と検証

Secrets Managerの存在確認時に
ResourceNotFoundExceptionが発生した。
対象のシークレットを新規作成することで解消した。

また、Gemini APIにassistantとmodelをそれぞれ指定し、
ロール変換の必要性について検証した。

| ロール | HTTPステータス |
|---|---|
| assistant | 200 |
| model | 200 |

assistantを指定した場合にエラーが発生すると予想したが、
実際には両方ともHTTP 200であった。

内部での解釈までは確認できていないため、
公式のAPI仕様に従いmodelへ変換する実装とした。

### 復元

index.pyとlambda.tfをgit restoreで元に戻し、
model_idをNova Liteに変更して再デプロイした。

Plan: 0 to add, 1 to change, 1 to destroy.

Apply complete! Resources: 0 added, 1 changed, 1 destroyed.

Gemini用IAMポリシーが削除され、
Lambdaのコードと環境変数が元の状態に戻った。

管理対象リソース数：36

No changes. Your infrastructure matches the configuration.

## 発展2-1：Blue/Greenデプロイ

### Blue環境の構築

実装と発展1の変更を復元した状態から開始した。

以下のTerraformファイルを変更した。

| ファイル | 変更内容 |
|---|---|
| lambda.tf | publish = trueの追加 |
| lambda_alias.tf | liveエイリアスの新規作成 |
| variables.tf | stable_versionとcanary_weightの追加 |
| outputs.tf | 最新バージョンの出力 |
| api_gateway.tf | Alias経由の呼び出しと権限設定 |

Terraform plan：

Plan: 3 to add, 3 to change, 2 to destroy.

API Gateway DeploymentとLambda Permissionの
置き換えが含まれていることを確認した。

Terraform apply：

Apply complete! Resources: 3 added, 3 changed, 2 destroyed.

Lambdaバージョン1が発行され、
liveエイリアスがバージョン1を参照することを確認した。

| 項目 | 結果 |
|---|---|
| Blueのモデル | us.amazon.nova-lite-v1:0 |
| 発行バージョン | 1 |
| エイリアス名 | live |
| エイリアスの参照先 | 1 |
| RoutingConfig | null |
| 管理対象リソース数 | 37 |

ただし、構築後に取得したCloudWatchログは空であり、
Alias経由の推論動作までは確認できていない。

### Greenのカナリアリリース計画

GreenとしてNova Microを選択し、
terraform.tfvarsを以下のように変更した。

    model_id       = "us.amazon.nova-micro-v1:0"
    stable_version = "1"
    canary_weight  = 0.10

Blueに90%、Greenに10%のトラフィックを
振り分ける構成を計画した。

Terraform plan：

Plan: 0 to add, 2 to change, 0 to destroy.

変更対象は以下の2つであった。

- aws_lambda_function.chat
  - MODEL_IDの変更
  - 新規バージョンの発行
- aws_lambda_alias.live
  - routing_configの追加

API GatewayやCloudFrontなどを再構築せずに、
新旧バージョンを切り替えられる計画であることを確認した。

### 昇格の判断基準

カナリアリリースの実施前に以下の基準を設定した。

- 初期測定として30回のリクエストを送信する。
- Greenへの実行が3件以上となるまで測定する。
- アプリケーションエラーが0件であること。
- ウォーム実行時の平均DurationがBlueの2倍以内であること。
- 回答内容が適切であり、不自然な途中終了がないこと。

### 到達状況

提出時点ではBlue環境の構築および
Greenの変更計画の作成まで実施した。

カナリアリリースのplanは未適用であるため、
実際のトラフィック配分、品質評価、昇格、
切り戻しおよびドリフト検証は未実施である。

## 気づき・考察

Terraformを用いることで、インフラの構成をコードとして管理し、
変更の影響を事前に確認してから適用できることを学んだ。

モデルの比較では、推論速度や費用だけでなく、
コールドスタートや会話履歴、出力トークン数の制限なども
考慮して評価する必要があると分かった。

Gemini APIへの変更では、API仕様の違いを吸収する処理と、
APIキーの安全な管理、最小権限の設定が重要であった。

また、Lambdaのバージョンとエイリアスを利用することで、
API Gatewayの接続先を維持しながら新旧バージョンを
切り替えられる仕組みを理解した。

## AIツールの利用

ChatGPTを実行手順、コード生成、Terraformの差分確認、
ログの分析、費用試算、解答の整理に利用した。

AWSの認証、コマンドの実行、Terraformの適用、
Webアプリの操作およびログ取得は自身で行った。

AIによる提案と実際の結果が異なる場合には、
実測結果を優先して考察した。

## 片付け

- [ ] 片付け済み
- [x] 後で行う

提出後に作業の継続を判断し、
2026年12月8日までを目安に片付けを行う予定である。

Terraformでアプリのリソースを削除した後、
S3バックエンドとSecrets Managerのシークレットも削除する。

片付けの結果は同じブランチに追記する。

## 付録：実行ログとTerraform plan

### 演習：Lambdaの初回plan

```text
# aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

### 演習：CloudWatch Logs

```text
2026-12-07T07:10:00.496000+00:00 2026/12/07/[$LATEST]39775a0765a04e3a9772b2ae8a33689d Using model: us.amazon.nova-lite-v1:0
2026-12-07T07:10:01.946000+00:00 2026/12/07/[$LATEST]39775a0765a04e3a9772b2ae8a33689d Bedrock response: {"output": {"message": {"content": [{"text": "AIエージェントは目標達成に向けて行動を選択し、環境と相互作用するシステムです。具体例として、カスタマーサポートのチャットボットが顧客の質問に答え、必要に応じて人間のオペレーターに引き継ぐことができます。対照的に、通常のLLM（Large Language Model）は与えられた入力に基づいてテキストを出力するだけで、環境や目標を認識しません。例えば、文章生成ツールが与えられたプロンプトに基づいてストーリーを生成するだけであり、それ以上の相互作用は行いません。このように、AIエージェントはより複雑な環境で自律的に行動し、LLMは単純なテキスト生成に特化しています。"}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 26, "outputTokens": 171, "totalTokens": 197, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T07:10:01.957000+00:00 2026/12/07/[$LATEST]39775a0765a04e3a9772b2ae8a33689d REPORT RequestId: b5d814f4-b2ad-4113-83d1-68dc3a105d9c	Duration: 3257.12 ms	Billed Duration: 3592 ms	Memory Size: 128 MB	Max Memory Used: 90 MB	Init Duration: 334.77 ms
```

### 実装：モデル変更plan

```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  ~ update in-place

Terraform will perform the following actions:

  # aws_lambda_function.chat will be updated in-place
  ~ resource "aws_lambda_function" "chat" {
        id                             = "simplechat-chat"
        tags                           = {}
        # (32 unchanged attributes hidden)

      ~ environment {
          ~ variables = {
              ~ "MODEL_ID"                = "us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"
                # (1 unchanged element hidden)
            }
        }

        # (3 unchanged blocks hidden)
    }

Plan: 0 to add, 1 to change, 0 to destroy.

Changes to Outputs:
  ~ model_id                   = "us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"
```

### 実装：Nova Microの推論ログ

```text
2026-12-07T07:19:36.922000+00:00 2026/12/07/[$LATEST]9b9c652d213646deb08f33d9527b3c85 Using model: us.amazon.nova-micro-v1:0
2026-12-07T07:19:39.250000+00:00 2026/12/07/[$LATEST]9b9c652d213646deb08f33d9527b3c85 Bedrock response: {"output": {"message": {"content": [{"text": "もちろんです。ResNet（Residual Network）とTransformerは、両方とも機械学習、特に深層学習において広く使用されるモデルアーキテクチャです。これらは画像処理や自然言語処理（NLP）など、様々なタスクで特徴抽出に使用されます。以下に、両者の特徴抽出の違いをまとめます。\n\n### ResNet（Residual Network）\n\n**特徴**\n\n1. **残差（Residual）ユニット**:\n   - ResNetは、深層ネットワークのトレーニングを容易にするために残差ユニット（レイヤ）を導入しました。これは、各レイヤの出力を、それ以前のレイヤの出力と直接的に加えることで、より深いネットワークを構築することを可能にします。\n\n2. **特徴マップの再利用**:\n   - 残差ユニットにより、前の層の特徴マップが後続の層に直接的に再利用されます。これは、歪みや過学習の問題を軽減します。\n\n3. **層数の深さ**:\n   - ResNetは非常に深い層（例えば、152層）を持つことができます。深い層は、より複雑なパターンや特徴を学習することが可能です。\n\n4. **転移学習**:\n   - ResNetは主に画像分類や物体検出タスクで使用され、転移学習の分野で成功を収めています。\n\n5. **特徴抽出の層**:\n   - ResNetは一般的に、より深い層がより高レベルの特徴（複雑なパターン）を抽出することを可能にします。初期の層は基本的な形状やテクスチャー、中間の層は複雑な物体部分を抽出します。\n\n### Transformer\n\n**特徴**\n\n1. **自注意力機構（Self-Attention Mechanism）**:\n   - Transformerは、自注意力機構を特徴抽出の中心に据えています。これは、入力の各トークン（単語や文字）が他のトークンにどのように関連するかを理解することで、より良い文脈を保持します。\n\n2. **並列処理**:\n   - 自注意力機構により、Transformerは入力データの各部分を並列的に処理することができます。従来のRNN（リカレントニューラルネットワーク）とは異なり、Transformerはシーケン"}], "role": "assistant"}}, "stopReason": "max_tokens", "usage": {"inputTokens": 13, "outputTokens": 512, "totalTokens": 525, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T07:19:39.262000+00:00 2026/12/07/[$LATEST]9b9c652d213646deb08f33d9527b3c85 REPORT RequestId: 675415e0-93f8-4a77-9afe-000f7267c7ff	Duration: 4162.08 ms	Billed Duration: 4502 ms	Memory Size: 128 MB	Max Memory Used: 90 MB	Init Duration: 339.03 ms
2026-12-07T07:22:48.912000+00:00 2026/12/07/[$LATEST]9b9c652d213646deb08f33d9527b3c85 Using model: us.amazon.nova-micro-v1:0
2026-12-07T07:22:49.703000+00:00 2026/12/07/[$LATEST]9b9c652d213646deb08f33d9527b3c85 Bedrock response: {"output": {"message": {"content": [{"text": "AIエージェントは、特定のタスクや環境内で動作し、ユーザーからの要求に応じて自動的に行動し、環境を変更する能力を持ちます。例えば、スマートホームAIエージェントはユーザーの指示に応じて温度を調整したり、特定のアクションを実行します。一方、通常のLLM（言語モデル）は、与えられた文脈に基づいて文章を生成する能力を持ちますが、ユーザーとの相互作用や環境の変更には対応しません。例えば、LLMは質問に答え、文章を生成しますが、部屋の温度を直接変更することはできません。"}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 26, "outputTokens": 141, "totalTokens": 167, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T07:22:49.721000+00:00 2026/12/07/[$LATEST]9b9c652d213646deb08f33d9527b3c85 REPORT RequestId: faef1c63-15e4-41bb-a920-fdced61953db	Duration: 809.09 ms	Billed Duration: 810 ms	Memory Size: 128 MB	Max Memory Used: 90 MB
```

### 実装：復元plan

```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  ~ update in-place

Terraform will perform the following actions:

  # aws_lambda_function.chat will be updated in-place
  ~ resource "aws_lambda_function" "chat" {
        id                             = "simplechat-chat"
        tags                           = {}
        # (32 unchanged attributes hidden)

      ~ environment {
          ~ variables = {
              ~ "MODEL_ID"                = "us.amazon.nova-micro-v1:0" -> "us.amazon.nova-lite-v1:0"
                # (1 unchanged element hidden)
            }
        }

        # (3 unchanged blocks hidden)
    }

Plan: 0 to add, 1 to change, 0 to destroy.

Changes to Outputs:
  ~ model_id                   = "us.amazon.nova-micro-v1:0" -> "us.amazon.nova-lite-v1:0"
```

### 発展1：Gemini変更plan

```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  + create
  ~ update in-place

Terraform will perform the following actions:

  # aws_iam_role_policy.chat_lambda_gemini will be created
  + resource "aws_iam_role_policy" "chat_lambda_gemini" {
      + id          = (known after apply)
      + name        = "gemini-secret-read"
      + name_prefix = (known after apply)
      + policy      = jsonencode(
            {
              + Statement = [
                  + {
                      + Action   = "secretsmanager:GetSecretValue"
                      + Effect   = "Allow"
                      + Resource = "arn:aws:secretsmanager:us-east-1:<ACCOUNT_ID>:secret:simplechat/gemini-api-key-<SUFFIX>"
                    },
                ]
              + Version   = "2012-10-17"
            }
        )
      + role        = "simplechat-chat-lambda-role"
    }

  # aws_lambda_function.chat will be updated in-place
  ~ resource "aws_lambda_function" "chat" {
        id                             = "simplechat-chat"
      ~ last_modified                  = "2026-12-07T07:25:23.000+0000" -> (known after apply)
      ~ source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM=" -> "jPWpI6DK0CYXI4iqGTDYJopNu8GmjfUKspG75k8A8ZA="
        tags                           = {}
        # (30 unchanged attributes hidden)

      ~ environment {
          ~ variables = {
              + "GEMINI_SECRET_ARN"       = "arn:aws:secretsmanager:us-east-1:<ACCOUNT_ID>:secret:simplechat/gemini-api-key-<SUFFIX>"
              ~ "MODEL_ID"                = "us.amazon.nova-lite-v1:0" -> "gemini-3.5-flash-lite"
                # (1 unchanged element hidden)
            }
        }

        # (3 unchanged blocks hidden)
    }

Plan: 1 to add, 1 to change, 0 to destroy.

Changes to Outputs:
  ~ model_id                   = "us.amazon.nova-lite-v1:0" -> "gemini-3.5-flash-lite"
```

### 発展1：Gemini推論ログ

```text
2026-12-07T07:32:24.846000+00:00 2026/12/07/[$LATEST]56e614e7499a496e84ff3914dd5c0dbf Using model: gemini-3.5-flash-lite
2026-12-07T07:32:28.467000+00:00 2026/12/07/[$LATEST]56e614e7499a496e84ff3914dd5c0dbf Gemini response: {"finishReason": "STOP", "usageMetadata": {"promptTokenCount": 25, "candidatesTokenCount": 145, "totalTokenCount": 170, "promptTokensDetails": [{"modality": "TEXT", "tokenCount": 25}], "serviceTier": "standard"}}
2026-12-07T07:32:28.486000+00:00 2026/12/07/[$LATEST]56e614e7499a496e84ff3914dd5c0dbf REPORT RequestId: 489cac6a-c3d6-496e-8674-b81a641c3278	Duration: 3639.92 ms	Billed Duration: 3971 ms	Memory Size: 128 MB	Max Memory Used: 91 MB	Init Duration: 330.14 ms
2026-12-07T07:32:35.495000+00:00 2026/12/07/[$LATEST]56e614e7499a496e84ff3914dd5c0dbf Using model: gemini-3.5-flash-lite
2026-12-07T07:32:36.291000+00:00 2026/12/07/[$LATEST]56e614e7499a496e84ff3914dd5c0dbf Gemini response: {"finishReason": "STOP", "usageMetadata": {"promptTokenCount": 195, "candidatesTokenCount": 134, "totalTokenCount": 329, "promptTokensDetails": [{"modality": "TEXT", "tokenCount": 195}], "serviceTier": "standard"}}
2026-12-07T07:32:36.293000+00:00 2026/12/07/[$LATEST]56e614e7499a496e84ff3914dd5c0dbf REPORT RequestId: 3b4f1874-b3e9-4f2f-92c6-968b5cf79c1b	Duration: 798.45 ms	Billed Duration: 799 ms	Memory Size: 128 MB	Max Memory Used: 91 MB
```

### 発展1：復元plan

```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  ~ update in-place
  - destroy

Terraform will perform the following actions:

  # aws_iam_role_policy.chat_lambda_gemini will be destroyed
  # (because aws_iam_role_policy.chat_lambda_gemini is not in configuration)
  - resource "aws_iam_role_policy" "chat_lambda_gemini" {
      - id          = "simplechat-chat-lambda-role:gemini-secret-read" -> null
      - name        = "gemini-secret-read" -> null
      - policy      = jsonencode(
            {
              - Statement = [
                  - {
                      - Action   = "secretsmanager:GetSecretValue"
                      - Effect   = "Allow"
                      - Resource = "arn:aws:secretsmanager:us-east-1:<ACCOUNT_ID>:secret:simplechat/gemini-api-key-<SUFFIX>"
                    },
                ]
              - Version   = "2012-10-17"
            }
        ) -> null
      - role        = "simplechat-chat-lambda-role" -> null
        # (1 unchanged attribute hidden)
    }

  # aws_lambda_function.chat will be updated in-place
  ~ resource "aws_lambda_function" "chat" {
        id                             = "simplechat-chat"
      ~ last_modified                  = "2026-12-07T07:31:43.000+0000" -> (known after apply)
      ~ source_code_hash               = "jPWpI6DK0CYXI4iqGTDYJopNu8GmjfUKspG75k8A8ZA=" -> "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
        tags                           = {}
        # (30 unchanged attributes hidden)

      ~ environment {
          ~ variables = {
              - "GEMINI_SECRET_ARN"       = "arn:aws:secretsmanager:us-east-1:<ACCOUNT_ID>:secret:simplechat/gemini-api-key-<SUFFIX>" -> null
              ~ "MODEL_ID"                = "gemini-3.5-flash-lite" -> "us.amazon.nova-lite-v1:0"
                # (1 unchanged element hidden)
            }
        }

        # (3 unchanged blocks hidden)
    }

Plan: 0 to add, 1 to change, 1 to destroy.

Changes to Outputs:
  ~ model_id                   = "gemini-3.5-flash-lite" -> "us.amazon.nova-lite-v1:0"
```

### 発展2-1：Blue構築plan

```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  + create
  ~ update in-place
-/+ destroy and then create replacement
+/- create replacement and then destroy

Terraform will perform the following actions:

  # aws_api_gateway_deployment.chatbot must be replaced
+/- resource "aws_api_gateway_deployment" "chatbot" {
      ~ created_date = "2026-12-07T07:04:46Z" -> (known after apply)
      ~ id           = "nrd7ht" -> (known after apply)
      ~ triggers     = {
          - "redeployment" = "14c23802f18a275e456f63c3346f91d2968fe8f6"
        } -> (known after apply) # forces replacement
        # (3 unchanged attributes hidden)
    }

  # aws_api_gateway_integration.chat_post will be updated in-place
  ~ resource "aws_api_gateway_integration" "chat_post" {
        id                      = "agi-579k5vsuta-y0bde0-POST"
      ~ uri                     = "arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:<ACCOUNT_ID>:function:simplechat-chat/invocations" -> (known after apply)
        # (18 unchanged attributes hidden)
    }

  # aws_api_gateway_stage.prod will be updated in-place
  ~ resource "aws_api_gateway_stage" "prod" {
      ~ deployment_id         = "nrd7ht" -> (known after apply)
        id                    = "ags-579k5vsuta-prod"
        tags                  = {}
        # (15 unchanged attributes hidden)
    }

  # aws_lambda_alias.live will be created
  + resource "aws_lambda_alias" "live" {
      + arn              = (known after apply)
      + description      = "Stable and canary routing"
      + function_name    = "simplechat-chat"
      + function_version = (known after apply)
      + id               = (known after apply)
      + invoke_arn       = (known after apply)
      + name             = "live"
      + region           = "us-east-1"
    }

  # aws_lambda_function.chat will be updated in-place
  ~ resource "aws_lambda_function" "chat" {
        id                             = "simplechat-chat"
      ~ publish                        = false -> true
      ~ qualified_arn                  = "arn:aws:lambda:us-east-1:<ACCOUNT_ID>:function:simplechat-chat:$LATEST" -> (known after apply)
      ~ qualified_invoke_arn           = "arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:<ACCOUNT_ID>:function:simplechat-chat:$LATEST/invocations" -> (known after apply)
        tags                           = {}
      ~ version                        = "$LATEST" -> (known after apply)
        # (28 unchanged attributes hidden)

        # (4 unchanged blocks hidden)
    }

  # aws_lambda_permission.api_gateway must be replaced
-/+ resource "aws_lambda_permission" "api_gateway" {
      ~ id                  = "AllowAPIGatewayInvoke" -> (known after apply)
      + qualifier           = "live" # forces replacement
      + statement_id_prefix = (known after apply)
        # (6 unchanged attributes hidden)
    }

Plan: 3 to add, 3 to change, 2 to destroy.

Changes to Outputs:
  + chat_lambda_latest_version = (known after apply)
```

### 発展2-1：Green変更plan（未適用）

```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  ~ update in-place

Terraform will perform the following actions:

  # aws_lambda_alias.live will be updated in-place
  ~ resource "aws_lambda_alias" "live" {
        id               = "arn:aws:lambda:us-east-1:<ACCOUNT_ID>:function:simplechat-chat:live"
        name             = "live"
        # (6 unchanged attributes hidden)

      + routing_config {
          + additional_version_weights = (known after apply)
        }
    }

  # aws_lambda_function.chat will be updated in-place
  ~ resource "aws_lambda_function" "chat" {
        id                             = "simplechat-chat"
      ~ qualified_arn                  = "arn:aws:lambda:us-east-1:<ACCOUNT_ID>:function:simplechat-chat:1" -> (known after apply)
      ~ qualified_invoke_arn           = "arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:<ACCOUNT_ID>:function:simplechat-chat:1/invocations" -> (known after apply)
        tags                           = {}
      ~ version                        = "1" -> (known after apply)
        # (29 unchanged attributes hidden)

      ~ environment {
          ~ variables = {
              ~ "MODEL_ID"                = "us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"
                # (1 unchanged element hidden)
            }
        }

        # (3 unchanged blocks hidden)
    }

Plan: 0 to add, 2 to change, 0 to destroy.

Changes to Outputs:
  ~ chat_lambda_latest_version = "1" -> (known after apply)
  ~ model_id                   = "us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"
```
