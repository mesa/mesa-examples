def analytical_mmc(arrival_rate, service_rate, c):
    """Compute analytical M/M/c steady-state metrics using the Erlang C formula.

    Returns:
        dict with analytical metrics, or None if system is unstable (rho >= 1).
    """
    rho = arrival_rate / (c * service_rate)
    if rho >= 1.0:
        return None

    a = arrival_rate / service_rate  # offered load

    # Compute Erlang B recursively to avoid overflowing a**c and c!.
    erlang_b = 1.0
    for servers in range(1, c + 1):
        offered = a * erlang_b
        erlang_b = offered / (servers + offered)
    erlang_c = erlang_b / (1 - rho + rho * erlang_b)

    return {
        "utilization": rho,
        "avg_wait_time": erlang_c / (c * service_rate * (1 - rho)),
        "avg_system_time": erlang_c / (c * service_rate * (1 - rho))
        + 1.0 / service_rate,
        "avg_queue_length": erlang_c * rho / (1 - rho),
        "prob_queuing": erlang_c,
    }
