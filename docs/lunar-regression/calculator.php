<?php
// Minimal WordPress registration stubs; no WordPress database or network calls.
define( 'ABSPATH', __DIR__ );
define( 'HOUR_IN_SECONDS', 3600 );
define( 'MINUTE_IN_SECONDS', 60 );
function add_action(...$args){} function add_filter(...$args){} function add_shortcode(...$args){}
function plugin_basename($file){return basename($file);}
function __($text,...$args){return $text;}
function esc_html($text){return htmlspecialchars((string)$text,ENT_QUOTES,'UTF-8');}
function wp_timezone_string(){return 'UTC';}
function get_option($key,$default=false){return $default;}
function get_transient($key){return $GLOBALS['cache'][$key]??false;}
function set_transient($key,$value,$ttl){$GLOBALS['cache'][$key]=$value;$GLOBALS['ttls'][$key]=$ttl;}
function current_user_can(...$args){return false;}
class WP_Error {public $message;function __construct($code,$message){$this->message=$message;}}
require dirname(__DIR__, 2).'/celestial-lunar-phase.php';
$reflection=new ReflectionClass('Celestial_Lunar_Phase_Widget');
$instance=$reflection->newInstanceWithoutConstructor();
function invoke_method($name,...$args){global $reflection,$instance;$method=$reflection->getMethod($name);$method->setAccessible(true);return $method->invoke($instance,...$args);}
$input=json_decode(stream_get_contents(STDIN),true);
$output=[];
foreach($input as $request){
    $mode=$request['mode'];
    if($mode==='phase'){$value=invoke_method('calculate_phase',new DateTimeImmutable($request['at']));}
    elseif($mode==='name'){$value=invoke_method('phase_name',$request['phase']);}
    elseif($mode==='reference'){$value=invoke_method('phase_reference_time',$request['date'],new DateTimeZone($request['tz']),strtotime($request['now']))->format(DATE_ATOM);}
    elseif($mode==='rise'){
        $value=invoke_method('calculate_moonrise_moonset',new DateTimeImmutable($request['date'].' 00:00:00',new DateTimeZone($request['tz'])),$request['lat'],$request['lon']);
        foreach($value as &$event){if($event instanceof DateTimeInterface)$event=$event->format(DATE_ATOM);}unset($event);
    }elseif($mode==='data'){
        $value=invoke_method('get_local_data',['latitude'=>'44.1294','longitude'=>'-92.2518','timezone'=>'America/Chicago'],$request['date'],$request['label']);
        foreach($value as &$event){if($event instanceof DateTimeInterface)$event=$event->format(DATE_ATOM);}unset($event);
        $value['_ttls']=array_values($GLOBALS['ttls']??[]);
    }else{throw new Exception('Unknown test operation');}
    $output[]=$value;
}
echo json_encode($output,JSON_THROW_ON_ERROR);
