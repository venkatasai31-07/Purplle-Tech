def calculate_queue_depth(events):
    queue_depth = 0
    
    # Sort events by timestamp to ensure correct state tracking
    sorted_events = sorted(events, key=lambda x: x.timestamp)

    for e in sorted_events:
        if e.event_type == "BILLING_QUEUE_JOIN":
            queue_depth += 1
        elif e.event_type == "BILLING_QUEUE_LEAVE":
            queue_depth -= 1
        
        # Safety: depth can't be negative in this context
        queue_depth = max(0, queue_depth)

    return queue_depth
