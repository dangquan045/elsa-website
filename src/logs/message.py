def build_message(
        level,
        function_name,
        step_purpose='',
        **kwargs
):
    return f'[{level}] [function: {function_name}] [step: {step_purpose}] {kwargs}'