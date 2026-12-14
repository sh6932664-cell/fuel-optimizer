from rest_framework import serializers


class OptimizeRouteSerializer(serializers.Serializer):
    start = serializers.CharField(
        max_length=255,
        trim_whitespace=True,
    )

    destination = serializers.CharField(
        max_length=255,
        trim_whitespace=True,
    )

    def validate(self, attrs):
        if attrs["start"].casefold() == attrs["destination"].casefold():
            raise serializers.ValidationError(
                "Start and destination must be different."
            )

        return attrs
