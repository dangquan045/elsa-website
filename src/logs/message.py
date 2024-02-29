def build_message(
        function_name='',
        step_purpose='',
        **kwargs
):
    return f'[function: {function_name}] [step: {step_purpose}] {kwargs}'