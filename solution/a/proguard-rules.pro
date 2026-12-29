# Rules applied to the release build in addition to the Android default rules.
# The Flutter embedding and its plugins ship their own consumer rules.

# Entry point used by the host side of the shopper/session platform channel.
-keep class dev.flutter.provider_shopper.SessionCodec { *; }

# Retrofit-style consumers of Gson reflection need the library itself intact.
-keep class com.google.gson.** { *; }
-keepattributes Signature

# Keep the Gson session model and its annotation metadata for release builds.
-keep class dev.flutter.provider_shopper.SessionRecord { *; }
-keepattributes *Annotation*
